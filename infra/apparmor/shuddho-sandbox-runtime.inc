# Shared read access survives both monotonic profile transitions. There are no
# execute, capability, mount, network or profile-change permissions here.
# Runtime is mounted read-only by bubblewrap; /tmp is its monitored private bind.
/{usr/,}lib{,32,64}/** mr,
/usr/bin/python3.11 mr,
/etc/ld.so.cache r,
/etc/python3.11/** r,
/usr/share/locale/** r,
/usr/lib/locale/** r,
/work/ r,
/work/** r,
/repo/ r,
/repo/** r,
/tmp/ rw,
/tmp/** rwk,
/dev/{null,zero,full,random,urandom,tty} rw,
/proc/ r,
/proc/{self,thread-self,[0-9]*}/ r,
/proc/{self,thread-self,[0-9]*}/{status,stat,limits,mountinfo,mounts} r,
/proc/{self,thread-self,[0-9]*}/attr/current r,
/proc/{self,thread-self,[0-9]*}/fd/ r,
/proc/{self,thread-self,[0-9]*}/fd/** r,
/proc/{self,thread-self,[0-9]*}/ns/{user,mnt,pid,net,ipc,uts} r,
# Scoped supervisor cleanup, child reaping and Docker stop delivery. These rules
# do not bypass ordinary UID/capability checks for signal delivery.
signal (send, receive) set=(chld, kill, term, int, pipe, xcpu, xfsz) peer=shuddho-sandbox-**,
signal (receive) peer=unconfined,
