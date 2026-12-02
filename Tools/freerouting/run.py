"""Run the pinned Freerouting release on a local DSN export."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

TOOLS = Path(__file__).resolve().parents[1]
ROOT = TOOLS.parent
JAR = Path(__file__).with_name('freerouting-2.6.0.jar')
DIGEST = 'a2929fe37767a71d119f52ac99a1615a9aa2b0538742fa514ddafd72a7785729'
JAVA = '/Applications/IntelliJ IDEA.app/Contents/jbr/Contents/Home/bin/java'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dsn', type=Path)
    parser.add_argument('ses', type=Path)
    parser.add_argument('--java', default=JAVA)
    args = parser.parse_args()
    source, output = args.dsn.resolve(), args.ses.resolve()
    if ROOT not in source.parents or ROOT not in output.parents:
        parser.error('Select input and output inside V6.')
    if source.suffix != '.dsn' or not source.is_file():
        parser.error('Choose an existing DSN export.')
    if output.suffix != '.ses' or output.exists() or not output.parent.is_dir():
        parser.error('Choose a new session filename in an existing folder.')
    if not JAR.is_file():
        parser.error(f'Place {JAR.name} beside run.py. The release and checksum are linked in Tools/README.md.')
    if hashlib.sha256(JAR.read_bytes()).hexdigest() != DIGEST:
        parser.error('The Freerouting archive differs from the upstream release digest.')
    with tempfile.TemporaryDirectory(dir=TOOLS) as scratch:
        work = Path(scratch)
        result = work / 'routed.ses'
        env = {**os.environ, 'XDG_CONFIG_HOME': scratch, 'XDG_DATA_HOME': scratch,
               'XDG_CACHE_HOME': scratch, 'TMPDIR': scratch}
        subprocess.run([args.java, '-Xmx3g', '-Djava.awt.headless=true', f'-Duser.home={work}',
                        f'-Djava.io.tmpdir={work}', f'-Djava.util.prefs.userRoot={work}',
                        '-jar', str(JAR), f'--user_data_path={work}', '--gui.enabled=false',
                        '--api_server.enabled=false', '--mcp_server.enabled=false',
                        '--profile.allow_telemetry=false', '--usage_and_diagnostic_data.disable_analytics=true',
                        '--router.neck_width_um=200', '--router.fanout.enabled=false',
                        '--router.optimizer.max_threads=2', '--router.optimizer.max_passes=3',
                        '-de', str(source), '-do', str(result)], cwd=work, env=env, check=True)
        if not result.is_file() or result.stat().st_size == 0:
            raise RuntimeError('Freerouting did not produce a session.')
        with result.open('rb') as src, output.open('xb') as dst:
            shutil.copyfileobj(src, dst)


if __name__ == '__main__':
    main()
