"""Run only on the maintainer's offline signing machine."""
from pathlib import Path
from getpass import getpass
import argparse,base64,json
from cryptography.hazmat.primitives import serialization as ser
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
import new_koogle_updates as updates
import new_koogle_help as guide

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("key",type=Path)
    parser.add_argument("reviewed",type=Path)
    parser.add_argument("--help-data",action="store_true")
    args=parser.parse_args()
    root=Path(__file__).resolve().parent
    if args.key.resolve().is_relative_to(root):
        parser.error("저장소 밖의 키를 지정하세요.")
    data=(guide.validate if args.help_data else updates.validate)(json.loads(args.reviewed.read_bytes()))
    key=ser.load_pem_private_key(args.key.read_bytes(),getpass("키 암호: ").encode())
    if not isinstance(key,Ed25519PrivateKey):
        parser.error("Ed25519 키 필요")
    dest=root/"updates"/("help.json" if args.help_data else "catalog.json")
    prev=json.loads(dest.read_bytes())
    if prev!={"status":"pending"} and data["revision"]<=prev["data"]["revision"]:
        parser.error("revision을 올리세요.")
    out={"data":data,"signature":base64.b64encode(key.sign(updates.canonical(data))).decode()}
    updates.core.atomic_write_json(dest,out)
    print("공개 키",base64.b64encode(key.public_key().public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)).decode())
if __name__=="__main__":
    main()
