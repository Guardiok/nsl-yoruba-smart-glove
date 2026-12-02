#!/usr/bin/env python3
"""Developer checks only: board/UART/classifier mocks are not physical validation."""
from pathlib import Path
import argparse,os,shutil,subprocess,sys,tempfile

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--sanitizers',action='store_true',help='Use AddressSanitizer and UBSan (supported host compiler required).');a=parser.parse_args()
    root=Path(__file__).resolve().parents[1];compiler=shutil.which(os.environ.get('CXX','g++')) or shutil.which('clang++')
    if not compiler:print('A host C++17 compiler is needed for these optional developer tests, not for normal PlatformIO upload.',file=sys.stderr);return 2
    with tempfile.TemporaryDirectory(prefix='imu36-tests-') as d:
        for source in ['native_tests.cpp','application_tests.cpp']:
            binary=Path(d)/(Path(source).stem+('.exe' if os.name=='nt' else ''))
            command=[compiler,'-std=c++17','-O1','-g','-Wall','-Wextra','-Werror','-I'+str(root/'tests/stubs'),'-I'+str(root/'src'),str(root/'tests'/source),'-o',str(binary)]
            if a.sanitizers:command+=['-fsanitize=address,undefined','-fno-omit-frame-pointer']
            subprocess.run(command,check=True)
            subprocess.run([str(binary)],check=True)
    return 0
if __name__=='__main__':
    try:sys.exit(main())
    except subprocess.CalledProcessError as e:sys.exit(e.returncode or 1)
