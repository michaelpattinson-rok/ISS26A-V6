"""Fetch verified Geant4 11.4 tables for the serial FTFP_BERT physics list."""
import hashlib
from pathlib import Path
import subprocess
import tarfile

from concurrent.futures import ThreadPoolExecutor

DEST=Path(__file__).resolve().parents[1]/'.tools/physics/data'
TABLES=[
 ('G4EMLOW','8.8','328330009df633f7e9b3a9f445745298','G4EMLOW'),
 ('G4PhotonEvaporation','6.1.2','d80ba9bdefcf9e23487a26adfa273304','PhotonEvaporation'),
 ('G4RadioactiveDecay','6.1.2','20d494f73d4bddabd7fab5c06a58895c','RadioactiveDecay'),
 ('G4PARTICLEXS','4.2','b63341cc97a472b04ff607b094493174','G4PARTICLEXS'),
 ('G4ENSDFSTATE','3.0','c500728534ce3e9fb2fefa0112eb3a74','G4ENSDFSTATE'),
 ('G4PII','1.3','05f2471dbcdf1a2b17cbff84e8e83b37','G4PII'),
 ('G4SAIDDATA','2.0','d5d4e9541120c274aeed038c621d39da','G4SAIDDATA')]


def fetch(row):
    name,version,digest,folder=row
    target=DEST/(folder+version)
    if (target/'.verified').is_file(): return
    archive=DEST/f'{name}.{version}.tar.gz'
    subprocess.run(['curl','-fsSL','--retry','2','--max-time','300','-o',archive,
                    'https://cern.ch/geant4-data/datasets/'+archive.name],check=True)
    with archive.open('rb') as f:
        if hashlib.file_digest(f,'md5').hexdigest()!=digest: raise ValueError(archive)
    with tarfile.open(archive) as tar: tar.extractall(DEST,filter='data')
    (target/'.verified').write_text(digest+'\n')
    archive.unlink()


if __name__=='__main__':
    DEST.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(3) as pool: list(pool.map(fetch,TABLES))
