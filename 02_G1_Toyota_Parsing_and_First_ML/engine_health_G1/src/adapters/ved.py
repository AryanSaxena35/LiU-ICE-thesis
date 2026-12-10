"""Memory-bounded VED original 7z reader using libarchive (no py7zr dependency)."""
from __future__ import annotations
import ctypes,ctypes.util,io
import pandas as pd
FEATURES=['Vehicle Speed[km/h]','Engine RPM[RPM]','MAF[g/sec]','Absolute Load[%]']
REQUIRED=['VehId']+FEATURES
class ArchiveStream:
 def __init__(self,path,chunk_size=4*1024*1024):
  self.path=str(path);self.chunk_size=chunk_size
  lib=ctypes.util.find_library('archive')
  if not lib:raise RuntimeError('No libarchive: extract 7z locally and use --csv-dir')
  l=self.l=ctypes.CDLL(lib);l.archive_read_new.restype=ctypes.c_void_p
  for fn in ['archive_read_support_format_all','archive_read_support_filter_all','archive_read_free']:getattr(l,fn).argtypes=[ctypes.c_void_p]
  l.archive_read_open_filename.argtypes=[ctypes.c_void_p,ctypes.c_char_p,ctypes.c_size_t]
  l.archive_read_next_header.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_void_p)]
  l.archive_entry_pathname.argtypes=[ctypes.c_void_p];l.archive_entry_pathname.restype=ctypes.c_char_p
  l.archive_read_data.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t];l.archive_read_data.restype=ctypes.c_ssize_t
 def __iter__(self):
  l=self.l;a=l.archive_read_new()
  try:
   l.archive_read_support_format_all(a);l.archive_read_support_filter_all(a)
   if l.archive_read_open_filename(a,self.path.encode(),10240):raise RuntimeError('Cannot open 7z archive')
   ptr=ctypes.c_void_p();buf=ctypes.create_string_buffer(self.chunk_size)
   while True:
    rc=l.archive_read_next_header(a,ctypes.byref(ptr))
    if rc==1:break
    if rc:raise RuntimeError(f'archive header error: {rc}')
    name=l.archive_entry_pathname(ptr).decode('utf8','replace')
    if not name.lower().endswith('.csv'):continue
    def chunks():
     while True:
      n=l.archive_read_data(a,buf,self.chunk_size)
      if n<0:raise RuntimeError(f'archive read error: {name}')
      if n==0:break
      yield buf.raw[:n]
    yield name,chunks()
  finally:l.archive_read_free(a)

def stream_csv_bytes(chunks):
 leftover=b'';head=None
 for chunk in chunks:
  buf=leftover+chunk;i=buf.rfind(b'\n')
  if i<0:leftover=buf;continue
  lines=buf[:i+1];leftover=buf[i+1:]
  if head is None:
   k=lines.index(b'\n');head=lines[:k].decode('utf-8-sig').strip().split(',');lines=lines[k+1:]
   if not set(REQUIRED)<=set(head):raise ValueError('Missing required VED columns')
  if lines.strip():yield pd.read_csv(io.BytesIO(lines),header=None,names=head,low_memory=False)
 if leftover.strip():
  if head is None:raise ValueError('Missing header')
  yield pd.read_csv(io.BytesIO(leftover),header=None,names=head,low_memory=False)

def stream_csv_file(path,chunk_size=4*1024*1024):
 with open(path,'rb') as f:
  def chunks():
   while True:
    b=f.read(chunk_size)
    if not b:break
    yield b
  yield from stream_csv_bytes(chunks())

def eligible(row):
 if not row:return 'unmatched'
 typ=str(row.get('Vehicle Type','')).upper();eng=str(row.get('Engine Configuration & Displacement','')).upper()
 if typ=='HEV':return 'hybrid'
 if typ!='ICE':return 'other'
 if 'DSL' in eng or 'DIESEL' in eng:return 'explicit_diesel'
 return 'ice_fuel_unverified'
