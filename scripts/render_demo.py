#!/usr/bin/env python3
import argparse

from robot_firewall.demo import render_split_screen

parser = argparse.ArgumentParser()
parser.add_argument("--output", default="results/robot_prompt_firewall_demo.mp4")
args = parser.parse_args()
print(render_split_screen(args.output))
