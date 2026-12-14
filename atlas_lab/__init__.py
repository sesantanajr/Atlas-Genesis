"""Atlas Lab - the local test app of Atlas Genesis.

Atlas Lab is a small web application that runs on your own computer: you
teach Atlas Genesis tasks by example, test what it produces, give feedback,
watch it consolidate experience into abstractions, train it on a curriculum
and measure, on unseen tasks, what the accumulated memory is worth.

It is deliberately a separate package from the cognitive core:

* ``atlas_genesis`` (the core) never imports networking, threading or
  process modules; ``tests/test_security.py`` checks this statically.
* ``atlas_lab`` (this shell) is the only place that opens a socket. It binds
  to the loopback interface only, serves its own static files, exposes a
  small JSON API and starts no processes (``tests/test_lab.py``).

Start it with ``python -m atlas_lab`` (or the ``atlas-lab`` command) and open
the address it prints.
"""
from atlas_genesis import __version__

__all__ = ["__version__"]
