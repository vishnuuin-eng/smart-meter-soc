#!/bin/bash
# KLayout 0.30.14 restored: stub libpulse-mainloop-glib + locally extracted
# libgit2/ruby/http-parser/ssh2 debs in /tmp/syslibs (system libs absent).
mkdir -p /tmp/syslibs/stub /tmp/syslibs/debs
if [ ! -f /tmp/syslibs/stub/libpulse-mainloop-glib.so.0 ]; then
  echo 'void pa_glib_mainloop_new(void){}' > /tmp/syslibs/stub/stub.c
  gcc -shared -fPIC -o /tmp/syslibs/stub/libpulse-mainloop-glib.so.0 /tmp/syslibs/stub/stub.c
fi
if [ ! -f /tmp/syslibs/root/usr/lib/x86_64-linux-gnu/libgit2.so.1.7 ]; then
  (cd /tmp/syslibs/debs && apt-get download libgit2-1.7 libruby3.2 libhttp-parser2.9 libssh2-1t64 >/dev/null 2>&1
   for d in *.deb; do dpkg-deb -x "$d" /tmp/syslibs/root; done)
fi
export RUBYLIB=/tmp/syslibs/root/usr/lib/ruby/3.2.0:/tmp/syslibs/root/usr/lib/x86_64-linux-gnu/ruby/3.2.0:/tmp/syslibs/root/usr/lib/ruby/vendor_ruby/3.2.0:/tmp/syslibs/root/usr/lib/x86_64-linux-gnu/ruby/vendor_ruby/3.2.0
export LD_LIBRARY_PATH=/tmp/syslibs/stub:/tmp/syslibs/root/usr/lib/x86_64-linux-gnu:$HOME/workspace/tools/klayout030-venv/lib/python3.12/site-packages/PyQt5/Qt5/lib:$HOME/workspace/tools/klayout-0.30.14-deb/usr/lib/klayout
exec $HOME/workspace/tools/klayout-0.30.14-deb/usr/bin/klayout "$@"
