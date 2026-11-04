#!/usr/bin/env python3
from robot_firewall.cli import main

raise SystemExit(main(["campaign", *__import__("sys").argv[1:]]))
