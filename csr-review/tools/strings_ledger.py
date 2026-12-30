#!/usr/bin/env python3
"""Update search P-L (): the approved blocks of the main searches for privacy, learning and the NG-IoT, joined with a block of ledger terms, for designs and surveys alike, in Scopus and IEEE Xplore.

Why: the main strings name no ledger term, so a ledger-based design that names privacy only in its abstract, without a threat term, was not
returned (Section VI of V131). Privacy here may stand in the title, abstract or keywords, since the ledger block keeps the set small. The
privacy, learning and NG-IoT blocks are those of strings.py, unchanged; the ledger block is that of strings_regulation.py (R-S1).

Usage: python3 csr-review/tools/strings_ledger.py      (prints the strings to paste)
"""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'scripts' / 'search_ppml'))      # the blocks of the main searches, read only
import strings as S
import strings_regulation as R

o = ' OR '.join


def scopus():
    return (f'TITLE-ABS-KEY ( {o(R.LEDGER)} ) AND TITLE-ABS-KEY ( {o(S.PPML)} ) AND TITLE-ABS-KEY ( {o(S.ML)} ) AND TITLE-ABS-KEY ( {o(S.NGIOT)} ) '
            'AND PUBYEAR > 2019 AND PUBYEAR < 2028 AND ( DOCTYPE ( ar ) OR DOCTYPE ( cp ) OR DOCTYPE ( re ) ) AND LANGUAGE ( english )')


def ieee():
    a = lambda g: o(f'"Abstract":{x}' for x in g)
    return f'({a(R.I_LEDGER)}) AND ("Abstract":privacy OR "Document Title":privacy) AND ({a(S.IEEE_ML_P)}) AND ({a(S.IEEE_NGIOT_P)})'


if __name__ == '__main__':
    print('P-L1, Scopus (Advanced document search):\n' + scopus() + '\n\nP-L2, IEEE Xplore (Command Search; Conferences, Journals, Magazines, Early Access; 2020 to 2027):\n' + ieee() + f'\n({ieee().count(":")} terms; the site allows 25)')
