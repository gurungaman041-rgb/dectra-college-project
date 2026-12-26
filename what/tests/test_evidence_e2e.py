import urllib.request
import json
import time

def run():
    # 1. Login
    data = json.dumps({'email': 'demo@copyshield.ai', 'password': 'CopyShield2026!'}).encode('utf-8')
    req = urllib.request.Request('http://127.0.0.1:8000/api/v1/auth/login', data=data, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req) as res:
        token = json.loads(res.read().decode('utf-8'))['access_token']

    # 2. Upload suspect file with substantial copied text
    copied_content = (
        "The rapid proliferation of generative artificial intelligence and large language models has "
        "transformed modern digital software engineering and intellectual property creation. Modern deep learning "
        "systems rely on multi-head attention mechanisms that project input sequence embeddings across parallel "
        "subspaces. As algorithmic systems synthesize literary passages, programmatic source code, and artistic media, "
        "the necessity of verifiable digital content provenance becomes paramount."
    )

    boundary = '----WebKitFormBoundaryProofEvidence123'
    parts = [
        f'--{boundary}',
        'Content-Disposition: form-data; name="file"; filename="suspect_student_paper.txt"',
        'Content-Type: text/plain',
        '',
        copied_content,
        f'--{boundary}',
        'Content-Disposition: form-data; name="is_registered_work"',
        '',
        'false',
        f'--{boundary}--',
        ''
    ]
    body = '\r\n'.join(parts).encode('utf-8')

    req_up = urllib.request.Request(
        'http://127.0.0.1:8000/api/v1/assets/upload',
        data=body,
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': f'multipart/form-data; boundary={boundary}'
        }
    )
    with urllib.request.urlopen(req_up) as res:
        asset = json.loads(res.read().decode('utf-8'))
        print(f"Uploaded Suspect Asset: {asset['filename']} (ID: {asset['id']})")

    # 3. Trigger Asynchronous Scan
    scan_data = json.dumps({'asset_id': asset['id'], 'scan_mode': 'inbound_detection'}).encode('utf-8')
    req_scan = urllib.request.Request(
        'http://127.0.0.1:8000/api/v1/scans/execute',
        data=scan_data,
        headers={'Authorization': f'Bearer {token}', 'Content-Type': 'application/json'}
    )
    with urllib.request.urlopen(req_scan) as res:
        scan_job = json.loads(res.read().decode('utf-8'))
        print(f"Scan Dispatched: {scan_job['id']}")

    # Wait 2 seconds for worker to complete
    time.sleep(2)

    # 4. Fetch Granular Evidence Dossier
    req_dos = urllib.request.Request(
        f'http://127.0.0.1:8000/api/v1/evidence/{scan_job["id"]}/dossier',
        headers={'Authorization': f'Bearer {token}'}
    )
    with urllib.request.urlopen(req_dos) as res:
        dossier = json.loads(res.read().decode('utf-8'))
        print(f"Evidence Specification: {dossier['evidence_specification']}")
        print(f"Total Evidence Items: {len(dossier['evidence_items'])}")
        
        for item in dossier['evidence_items']:
            print("=" * 60)
            print(f" Evidence Item ID: {item['evidence_id']}")
            print(f" Mathematical Similarity: {item['similarity_score']}%")
            print(f" Reference Source: {item['source_attribution']['source_title']}")
            print(f" Claimant / Author: {item['source_attribution']['registered_claimant']}")
            print(f" Copyright ID: {item['source_attribution']['copyright_identifier']}")
            print(f" Verbatim Common Words: {item['identical_word_count']}")
            print(f" Evidentiary Weight: {item['evidentiary_value']}")
            print(f" Common Phrases Sample: {item['common_verbatim_phrases'][:2]}")
            print("=" * 60)

if __name__ == '__main__':
    run()
