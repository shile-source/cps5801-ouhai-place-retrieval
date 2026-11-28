"""Bounded loopback check with an explicit Windows nonblocking-connect completion."""
import select
import socket
import sys


def probe(port):
    with socket.socket() as connection:
        connection.setblocking(False)
        code=connection.connect_ex(('127.0.0.1',port))
        if code in (10035,10036,115):
            _,writable,errors=select.select([],[connection],[connection],3)
            if not writable and not errors:return 2
            code=connection.getsockopt(socket.SOL_SOCKET,socket.SO_ERROR)
        return 0 if code==0 else 1 if code in (10061,111) else 2


if __name__=='__main__':sys.exit(probe(int(sys.argv[1])))
