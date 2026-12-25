#!/bin/bash
export LD_LIBRARY_PATH=$HOME/workspace/tools/klayout030-venv/lib/python3.12/site-packages/PyQt5/Qt5/lib:/tmp/syslibs/usr/lib/x86_64-linux-gnu:$HOME/workspace/tools/klayout-0.30.14-deb/usr/lib/klayout
export RUBYLIB=/tmp/syslibs/usr/lib/ruby/3.2.0:/tmp/syslibs/usr/lib/x86_64-linux-gnu/ruby/3.2.0:/tmp/syslibs/usr/lib/ruby/vendor_ruby/3.2.0:/tmp/syslibs/usr/lib/x86_64-linux-gnu/ruby/vendor_ruby/3.2.0
exec $HOME/workspace/tools/klayout-0.30.14-deb/usr/bin/klayout "$@"
