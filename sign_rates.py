"""Offline publisher. Keep encrypted private key outside the checkout."""
import argparse
import base64
from getpass import getpass
import json
import os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization as ser
import new_koogle_rates as rates

def sign(data, private):
    rates.validate(data)
    public=private.public_key().public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)
    return {"key":base64.b64encode(public).decode(),"data":data,
            "signature":base64.b64encode(private.sign(rates.canonical(data))).decode()}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("key",type=Path)
    group=ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--init",action="store_true")
    group.add_argument("--reviewed",type=Path)
    args=ap.parse_args()
    root=Path(__file__).resolve().parent
    if args.key.resolve().is_relative_to(root):
        ap.error("발행 키는 저장소 밖에 보관하세요.")
    password=getpass("발행 키 암호: ").encode()
    if args.init:
        if not password or password!=getpass("암호 확인: ").encode():
            ap.error("암호를 확인하세요.")
        private=Ed25519PrivateKey.generate()
        pem=private.private_bytes(ser.Encoding.PEM,ser.PrivateFormat.PKCS8,ser.BestAvailableEncryption(password))
        with os.fdopen(os.open(args.key,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"wb") as f:
            f.write(pem)
        print(base64.b64encode(private.public_key().public_bytes(ser.Encoding.Raw,ser.PublicFormat.Raw)).decode())
        return
    private=ser.load_pem_private_key(args.key.read_bytes(),password)
    if not isinstance(private,Ed25519PrivateKey):
        ap.error("Ed25519 키가 필요합니다.")
    data=json.loads(args.reviewed.read_bytes())
    dest=root/"rates"/"catalog.json"
    old=json.loads(dest.read_bytes())
    env=sign(data,private)
    if old!={"status":"pending"}:
        rates.require(old["key"]==env["key"],"기존 키와 다릅니다")
        prev=rates.verify(old)
        rates.require(data["revision"]>prev["revision"] and all(r in data["tables"] for r in prev["tables"]),"버전·이력 오류")
    rates.core.atomic_write_json(dest,env)

if __name__=="__main__":
    main()
