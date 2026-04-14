# /// script
# requires-python = ">=3.12"
# ///
# Usage: python3 build_journal_updates.py <working-dir>
#
# Reads journals_p*.json, alias_map.json, created_assets_lookup.json, and
# (optionally) event_type_overrides.json from the working directory, then
# writes triage_journal_updates.json and coverage_report.txt.
import json
import glob
import re
import sys


def load_journals(working_dir):
    all_journals = []
    seen_ids = set()
    for path in sorted(glob.glob(f'{working_dir}/journals_p*.json')):
        with open(path) as f:
            data = json.load(f)
            for r in data['results']:
                jid = r['journal']['id']
                if jid not in seen_ids:
                    seen_ids.add(jid)
                    all_journals.append(r)
    return all_journals


def get_desc_part(desc):
    for p in desc.split(' | '):
        if p.startswith('Description: '):
            return p[len('Description: '):]
    return desc


def resolve_issuer(desc_part, alias_map):
    if not desc_part:
        return None
    m = re.match(r'^\d+ - (.+)', desc_part)
    text = m.group(1) if m else desc_part
    for alias, canonical in sorted(alias_map.items(), key=lambda x: -len(x[0])):
        if alias in text:
            return canonical
    return None


def pick_asset_id(issuer_name, desc_part, created_assets):
    assets = created_assets.get(issuer_name, [])
    if not assets:
        return None
    if len(assets) == 1:
        return assets[0][2]

    dl = desc_part.lower()

    if 'warrant' in dl:
        for a in assets:
            if a[0] == 'WARRANTS':
                return a[2]
    if any(kw in dl for kw in ['convertible', 'note conversion', 'note purchase',
                                'note write up', 'note convert', 'note payoff', 'note into']):
        for a in assets:
            if a[0] == 'CONVERTIBLE_DEBT':
                return a[2]
    m = re.search(r'series\s+([\w-]+)', dl)
    if m:
        series = m.group(1).lower()
        for a in assets:
            if series in a[1].lower():
                return a[2]
    if any(kw in dl for kw in ['common stock', 'common share', 'ipo', 'closing price']):
        for a in assets:
            if a[0] == 'COMMON_EQUITY':
                return a[2]
    if 'preferred' in dl:
        for a in assets:
            if a[0] == 'PREFERRED_EQUITY' and a[1].lower() in dl:
                return a[2]
        preferred = [a for a in assets if a[0] == 'PREFERRED_EQUITY']
        if len(preferred) == 1:
            return preferred[0][2]
    # Last resort: first asset (may need manual review)
    return assets[0][2]


def main():
    working_dir = sys.argv[1]

    all_journals = load_journals(working_dir)

    with open(f'{working_dir}/created_assets_lookup.json') as f:
        created_assets = json.load(f)

    with open(f'{working_dir}/alias_map.json') as f:
        alias_map = json.load(f)

    try:
        with open(f'{working_dir}/event_type_overrides.json') as f:
            event_type_overrides = json.load(f)
    except FileNotFoundError:
        event_type_overrides = {}

    output_journals = []
    mapped = 0
    unmapped_no_issuer = 0
    unmapped_no_asset = 0
    unmapped_details = []

    for r in all_journals:
        j = r['journal']
        gluuid = j['gluuid']
        validation = r.get('validation', {})
        issues_by_line = validation.get('issues_by_line', {})

        event_type_override = event_type_overrides.get(gluuid)

        line_lookup = {line['gluuid']: line for line in r['lines'] if 'gluuid' in line}

        lines_out = []
        for line_gluuid, issues in issues_by_line.items():
            issue_labels = {issue['label'] for issue in issues}
            if 'Missing asset' not in issue_labels and 'Missing issuer' not in issue_labels:
                continue

            line = line_lookup.get(line_gluuid)
            if not line:
                continue

            if line.get('asset') and line['asset'].get('id'):
                continue

            desc_part = get_desc_part(line.get('description', ''))
            issuer = resolve_issuer(desc_part, alias_map)
            if not issuer:
                unmapped_no_issuer += 1
                unmapped_details.append(f'NO_ISSUER: {desc_part[:100]}')
                continue

            asset_id = pick_asset_id(issuer, desc_part, created_assets)
            if not asset_id:
                unmapped_no_asset += 1
                unmapped_details.append(f'NO_ASSET:{issuer}: {desc_part[:80]}')
                continue

            lines_out.append({'gluuid': line_gluuid, 'asset_id': asset_id})
            mapped += 1

        has_lines = len(lines_out) > 0
        has_et_change = event_type_override is not None

        if not has_lines and not has_et_change:
            continue

        journal_entry = {'gluuid': gluuid, 'journal_lines': lines_out}
        if has_et_change:
            journal_entry['event_type'] = event_type_override

        output_journals.append(journal_entry)

    output = {'journals': output_journals}
    output_path = f'{working_dir}/triage_journal_updates.json'
    with open(output_path, 'w') as f:
        json.dump(output, f, indent=2)

    journals_with_et = sum(1 for j in output_journals if 'event_type' in j)
    journals_lines_only = sum(1 for j in output_journals if 'event_type' not in j)
    total_lines = sum(len(j['journal_lines']) for j in output_journals)

    report_lines = [
        f'Total source journals: {len(all_journals)}',
        f'Journals in update payload: {len(output_journals)}',
        f'  With event_type change: {journals_with_et}',
        f'  Lines-only (no event_type change): {journals_lines_only}',
        f'Total asset_id line mappings: {total_lines}',
        f'Lines mapped: {mapped}',
        f'Lines skipped (no issuer found): {unmapped_no_issuer}',
        f'Lines skipped (no asset for issuer): {unmapped_no_asset}',
        '',
    ]

    if unmapped_details:
        unique = sorted(set(unmapped_details))
        report_lines.append(f'Unmapped details ({len(unique)} unique):')
        for d in unique:
            report_lines.append(f'  {d}')

    report = '\n'.join(report_lines)

    report_path = f'{working_dir}/coverage_report.txt'
    with open(report_path, 'w') as f:
        f.write(report)

    print(report)
    print(f'\nUpdate payload: {output_path}')
    print(f'Coverage report: {report_path}')


if __name__ == '__main__':
    main()
