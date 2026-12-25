#!/bin/bash
# KLayout 0.30.14 restored: stub libpulse-mainloop-glib (no pa_* symbols needed, batch)
mkdir -p /tmp/syslibs/stub
if [ ! -f /tmp/syslibs/stub/libpulse-mainloop-glib.so.0 ]; then
  echo 'void pa_glib_mainloop_new(void){}' > /tmp/syslibs/stub/stub.c
  gcc -shared -fPIC -o /tmp/syslibs/stub/libpulse-mainloop-glib.so.0 /tmp/syslibs/stub/stub.c
fi
export LD_LIBRARY_PATH=/tmp/syslibs/stub:$HOME/workspace/tools/klayout030-venv/lib/python3.12/site-packages/PyQt5/Qt5/lib:$HOME/workspace/tools/klayout-0.30.14-deb/usr/lib/klayout
exec $HOME/workspace/tools/klayout-0.30.14-deb/usr/bin/klayout "$@"
