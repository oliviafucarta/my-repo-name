# /// script
# requires-python = ">=3.12"
# ///
# Usage: python3 batch_creation_payload.py <absolute-path-to-input-json> [batch-size=10]
#
# Splits an issuers creation payload into batches to avoid HTTP timeouts.
# Writes batch_1.json, batch_2.json, ... to the same directory as the input file.
import json
import sys
import os


def main():
    input_path = sys.argv[1]
    batch_size = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    output_dir = os.path.dirname(input_path)

    with open(input_path) as f:
        data = json.load(f)

    issuers = data['issuers']
    total_batches = (len(issuers) - 1) // batch_size + 1

    for i in range(0, len(issuers), batch_size):
        batch_num = i // batch_size + 1
        batch = {'issuers': issuers[i:i + batch_size]}
        batch_path = f'{output_dir}/batch_{batch_num}.json'
        with open(batch_path, 'w') as f:
            json.dump(batch, f, indent=2)
        names = [iss['issuer_name'] for iss in batch['issuers']]
        print(f'Batch {batch_num}/{total_batches}: {len(batch["issuers"])} issuers -> {batch_path}')
        for name in names:
            print(f'  {name}')

    print(f'\n{total_batches} batch(es) created from {len(issuers)} issuers')


if __name__ == '__main__':
    main()
