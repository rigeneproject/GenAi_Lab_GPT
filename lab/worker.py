"""Esegue il pilota una volta e resta in quiescenza sul disco persistente."""
import signal
import sys
import threading

from .__main__ import main

if __name__ == "__main__":
    sys.argv[1:] = ["--live", "--workspace", "/var/data/lab"]
    status = main()
    print(f"Pilota in quiescenza, esito {status}.", flush=True)
    stop = threading.Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    stop.wait()
