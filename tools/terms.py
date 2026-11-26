"""Recurring term candidates for the glossary: katakana runs and 『』-quoted names, with counts and areas.

    terms.py [MIN]      (MIN occurrences, default 5)
"""
import collections
import glob
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import script  # noqa: E402

KATA = re.compile(r'[ァ-ヺー・]{2,}')
QUOTE = re.compile(r'『([^』]{1,20})』')


def main():
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    count, where = collections.Counter(), collections.defaultdict(set)
    for p in sorted(glob.glob(os.path.join(script.SCRIPT, '*.csv'))):
        area = os.path.basename(p)[5:7]
        for jp, _ in script.load(os.path.basename(p).replace('.csv', '.bin')).values():
            for t in KATA.findall(jp) + QUOTE.findall(jp):
                t = t.strip('ー・')
                if len(t) >= 2:
                    count[t] += 1
                    where[t].add(area)
    for t, n in count.most_common():
        if n >= least:
            print('%5d  %-20s %s' % (n, t, ','.join(sorted(where[t]))))


if __name__ == '__main__':
    main()
