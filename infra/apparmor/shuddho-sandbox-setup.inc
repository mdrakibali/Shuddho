# Trusted bubblewrap 0.8.0 namespace construction only. This fragment is absent
# from the payload profile, whose intersection removes every mount/capability
# permission before project code loads. No Docker capability is added.
capability sys_admin,
capability sys_chroot,
capability setuid,
capability setgid,
capability net_admin,
# Bubblewrap's user-namespace handshake uses local sockets, never IP networking.
network unix stream,
network unix dgram,
network unix seqpacket,
network netlink raw,
/ r,
/oldroot/ r,
/oldroot/** r,
/newroot/ rw,
/newroot/** rw,
/proc/{self,thread-self,[0-9]*}/{uid_map,gid_map,setgroups} rw,
/oldroot/proc/{self,thread-self,[0-9]*}/{uid_map,gid_map,setgroups} rw,
# Bubblewrap reads the unmapped ID pair before building its user namespace.
# These are read-only setup inputs, not payload proc/sys authority.
/proc/sys/kernel/overflow{uid,gid} r,
/proc/filesystems r,

# Source: containers/bubblewrap v0.8.0 bubblewrap.c and bind-mount.c. Exact mount
# types/paths/options intentionally fail closed on a different host sequence.
# Propagation, bind and bind-remount calls include MS_SILENT in that source.
mount options=(rw,silent,rslave) -> /,
mount fstype=tmpfs options=(rw,nosuid,nodev) tmpfs -> /tmp/,
mount options=(rw,silent,rbind) /tmp/newroot/ -> /tmp/newroot/,
pivot_root oldroot=/tmp/oldroot/ /tmp/,

mount fstype=proc options=(rw,nosuid,nodev,noexec) proc -> /newroot/proc/,
mount fstype=tmpfs options=(rw,nosuid,nodev) tmpfs -> /newroot/dev/,
mount fstype=devpts options=(rw,nosuid,noexec) devpts -> /newroot/dev/pts/,
mount options=(rw,silent,rbind) /oldroot/usr/bin/python3.11 -> /newroot/usr/bin/python3.11,
mount options=(rw,silent,rbind) /oldroot/{usr/lib,lib,lib64}/ -> /newroot/{usr/lib,lib,lib64}/,
mount options=(rw,silent,rbind) /oldroot/tmp/shuddho-sandbox-source-*/{main,launcher}.py -> /newroot/work/{main,launcher}.py,
mount options=(rw,silent,rbind) /oldroot/tmp/shuddho-sandbox-source-*/repository/ -> /newroot/repo/,
mount options=(rw,silent,rbind) /oldroot/tmp/shuddho-sandbox-scratch-*/ -> /newroot/tmp/,
mount options=(rw,silent,rbind) /oldroot/dev/{null,zero,full,random,urandom,tty} -> /newroot/dev/{null,zero,full,random,urandom,tty},
# Read-only covers for the proc paths selected by bubblewrap's --proc option.
mount options=(rw,silent,rbind) /newroot/proc/{sys,sysrq-trigger,irq,bus}{,/} -> /newroot/proc/{sys,sysrq-trigger,irq,bus}{,/},

# A bind first retains inherited flags, then bubblewrap hardens it. These are
# explicit flag sets for the reviewed image lane, not an arbitrary mount grant.
mount options=(remount,bind,silent,ro,nosuid,nodev) -> /newroot/{,usr/bin/python3.11,usr/lib{,/**},lib{,64}{,/**},work/{main,launcher}.py,repo{,/**},dev/,proc/{sys,sysrq-trigger,irq,bus}{,/**}},
mount options=(remount,bind,silent,ro,nosuid,nodev,relatime) -> /newroot/{,usr/bin/python3.11,usr/lib{,/**},lib{,64}{,/**},work/{main,launcher}.py,repo{,/**},dev/,proc/{sys,sysrq-trigger,irq,bus}{,/**}},
mount options=(remount,bind,silent,ro,nosuid,nodev,noexec,relatime) -> /newroot/proc/{sys,sysrq-trigger,irq,bus}{,/**},
mount options=(remount,bind,silent,rw,nosuid,nodev) -> /newroot/tmp/,
mount options=(remount,bind,silent,rw,nosuid,nodev,relatime) -> /newroot/tmp/,
mount options=(remount,bind,silent,rw,nosuid) -> /newroot/dev/{null,zero,full,random,urandom,tty},
mount options=(remount,bind,silent,rw,nosuid,noexec,relatime) -> /newroot/dev/{null,zero,full,random,urandom,tty},

mount options=(rw,silent,rprivate) -> /oldroot/,
umount /oldroot/,
pivot_root oldroot=/newroot/ /newroot/,
umount /,
