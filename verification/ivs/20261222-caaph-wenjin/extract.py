import ctypes as c, pathlib, sys
a=c.CDLL('libarchive.so.13')
P=c.c_void_p
def f(n,rest,*args):
 x=getattr(a,n); x.restype=rest; x.argtypes=args; return x
new=f('archive_read_new',P); sup=f('archive_read_support_filter_all',c.c_int,P); fm=f('archive_read_support_format_all',c.c_int,P)
op=f('archive_read_open_filename',c.c_int,P,c.c_char_p,c.c_size_t)
next=f('archive_read_next_header',c.c_int,P,c.POINTER(P)); name=f('archive_entry_pathname',c.c_char_p,P)
read=f('archive_read_data',c.c_ssize_t,P,P,c.c_size_t); skip=f('archive_read_data_skip',c.c_int,P); free=f('archive_read_free',c.c_int,P)
ar=new();sup(ar);fm(ar);assert op(ar,b'release.7z',10240)==0
e=P();buf=c.create_string_buffer(65536)
while next(ar,c.byref(e))==0:
 n=name(e).decode(); print(n)
 if n.lower().endswith('.otf') or n.lower().endswith('license.md'):
  safe=pathlib.Path(n).name
  with open(safe,'wb') as out:
   while True:
    k=read(ar,buf,len(buf))
    if k<0:raise ValueError(n)
    if not k:break
    out.write(buf.raw[:k])
 else:skip(ar)
free(ar)
