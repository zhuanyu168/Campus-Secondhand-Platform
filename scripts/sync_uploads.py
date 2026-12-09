"""Copy uploaded files without overwriting different content; save SHA-256 manifest."""
import argparse
import hashlib
from pathlib import Path
import shutil
from migration_common import timestamp, write_json


def sync(source, destination, output):
    source, destination = source.resolve(), destination.resolve()
    if source == destination or source in destination.parents:
        raise ValueError('Choose a separate destination outside the source tree.')
    if not source.is_dir():
        raise ValueError('Source uploads directory does not exist.')
    records = []
    for path in sorted(source.rglob('*')):
        if path.is_symlink():
            raise ValueError('Symbolic links are not accepted: ' + str(path))
        if not path.is_file() or path.name == '.gitkeep':
            continue
        relative = path.relative_to(source)
        target = destination / relative
        if not target.resolve().is_relative_to(destination):
            raise ValueError('Destination path escaped its root.')
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest() != digest:
            raise ValueError('Refusing to overwrite different content: ' + str(relative))
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.exists():
            shutil.copy2(path, target)
        copied = hashlib.sha256(target.read_bytes()).hexdigest()
        records.append({'relative_path':relative.as_posix(),'bytes':path.stat().st_size,
            'source_sha256':digest,'target_sha256':copied,'passed':digest == copied})
    write_json(output,{'checked_at':timestamp(),'status':'PASSED','files':records})
    print(f'Uploads copied and verified: {len(records)} files')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=Path('app/static/uploads'))
    parser.add_argument('--destination',type=Path,required=True)
    parser.add_argument('--report',type=Path,default=Path('evidence/migration/uploads.json'))
    args = parser.parse_args()
    sync(args.source,args.destination,args.report)
