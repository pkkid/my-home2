"""A plain drinking glass: with the last drop of orange juice or milk, or with water, milk, or juice."""
from garagekit import *
LOW, HIGH = 0.0101, 0.0950


def drop(name, mat): fuse(name, [turned([(0.0250, 0), (0.0284, 0.0028), (0.0287, 0.0060), (0.0275, 0.0062), (0, 0.0062)], (0, 0, 0.0100), (0, 0, 1), mat, 40, role="dynamic")], "dynamic")


def build():
    prof = [(0, 0.0012), (0.0230, 0.0012), (0.0255, 0.0), (0.0290, 0.0010), (0.0302, 0.0050), (0.0320, 0.060), (0.0340, 0.1180), (0.0334, 0.1195), (0.0326, 0.1185), (0.0304, 0.060), (0.0284, 0.0130), (0.0250, 0.0100), (0, 0.0095)]
    o = turned(prof, (0, 0, 0), (0, 0, 1), "glass-clear", 48, 60, role="glass"); o.name = "glass"; drop("leftovers", "juice-orange"); drop("leftovers-milk", "liquid-milk")
    # The browser makes them lower and a little narrower with every sip.
    for name, mat in (("drink-water", "liquid-water"), ("drink-milk", "liquid-milk"), ("drink-juice", "juice-orange")):
        o = fuse(name, [turned([(0, 0), (0.0246, 0), (0.0281, 0.0032), (0.0299, 0.0499), (0.0313, HIGH - LOW - 0.0006), (0.0306, HIGH - LOW), (0, HIGH - LOW)], (0, 0, 0), (0, 0, 1), mat, 40, 60, role="dynamic")], "dynamic"); o.location = (0, 0, LOW)
