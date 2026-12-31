"""Isolate the extra guidance storage. USB media still prepares four headers."""
from check188_worker import check
from check202_slots import layout


def candidate(exercise):
    return check(exercise,split=True,idle=True,packet=True,reserve=True)


if __name__=='__main__':
    candidate(layout)
