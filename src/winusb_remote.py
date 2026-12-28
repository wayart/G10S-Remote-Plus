"""Access only the dedicated WinUSB interface GUID and matching G10S IDs."""
import ctypes as c
import uuid
from ctypes import wintypes as w

P = c.c_void_p
D = w.DWORD
B = c.c_ubyte
k = c.WinDLL("kernel32", use_last_error=True)
usb = c.WinDLL("winusb", use_last_error=True)
cm = c.WinDLL("cfgmgr32")
GUID = uuid.UUID("8CDCAE94-152C-45BF-921D-F82CC039A14A").bytes_le
k.CreateFileW.restype = P


class Endpoint(c.Structure):
    _fields_ = [("kind",D),("address",B),("size",w.WORD),("interval",B)]


def check(ok):
    if not ok:
        raise c.WinError(c.get_last_error())


def paths():
    size = D()
    if cm.CM_Get_Device_Interface_List_SizeW(c.byref(size),GUID,None,0):
        return []
    buf = c.create_unicode_buffer(size.value)
    if cm.CM_Get_Device_Interface_ListW(GUID,None,buf,size,0):
        return []
    return [s for s in buf[:].split("\0") if s]


class Pipe:
    def __init__(self, port):
        prefix = rf"\\?\usb#vid_1915&pid_1025&mi_0{port}#"
        found = [p for p in paths() if p.lower().startswith(prefix)]
        if len(found)!=1 or port not in (2,3):
            raise FileNotFoundError(f"MI_0{port} 独占接口数量 {len(found)}")
        self.file = P(k.CreateFileW(found[0],0xC0000000,3,None,3,0x40000000,None))
        check(self.file.value != P(-1).value)
        self.handle = P()
        try:
            check(usb.WinUsb_Initialize(self.file,c.byref(self.handle)))
            desc = (B*9)()
            check(usb.WinUsb_QueryInterfaceSettings(self.handle,0,desc))
            if desc[2]!=port or desc[5]!=3:
                raise ValueError("不匹配的飞鼠接口")
            ep = Endpoint()
            for i in range(desc[4]):
                check(usb.WinUsb_QueryPipe(self.handle,0,i,c.byref(ep)))
                if ep.kind==3 and ep.address & 128:
                    break
            else:
                raise ValueError("找不到输入端点")
            self.endpoint = ep.address
            self.buf = (B*ep.size)()
            check(usb.WinUsb_SetPipePolicy(self.handle,self.endpoint,3,4,c.byref(D(300))))
        except Exception:
            self.close()
            raise

    def read(self):
        n = D()
        if not usb.WinUsb_ReadPipe(self.handle,self.endpoint,self.buf,len(self.buf),c.byref(n),None):
            if c.get_last_error() == 121:
                return b""
            raise c.WinError(c.get_last_error())
        return bytes(self.buf[:n.value])

    def close(self):
        if self.handle.value:
            usb.WinUsb_Free(self.handle)
        k.CloseHandle(self.file)

    def __enter__(self):
        return self

    def __exit__(self,*args):
        self.close()
