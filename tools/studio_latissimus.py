"""Inputs from the Piece 2 manual correction study, kept outside the application."""
RIBS = ["292738f2-a473-4350-9e28-981c277d6f45", "5cabab54-84e3-4123-99d6-24543584f6f2",
        "953cff64-391d-41fc-b01e-2ae1a022d6e0"]
ARM = ["ed92c926-1113-4f81-95de-aed9d835597f"]
GROUPS = [dict(sources=RIBS, cut=dict(axis="Y", above=True, at=-55)),
          dict(sources=ARM, cut=dict(axis="X", above=True, at=-260))]
REQUEST = dict(groups=GROUPS, links=[dict(enabled=True, sections=[])],
               openings=[[[-188,-500,1190],[-188,500,1190]]])
HANDLES = [dict(index=1711, radius=60, delta=[-4.49,-1.17,.96]),
           dict(index=1027, radius=45, delta=[.55,-1.5,1.7]),
           dict(index=2182, radius=25, delta=[.65,.44,.9]),
           dict(index=743, radius=22, delta=[.2,-.5,1.55])]
CLOSE = dict(tool="close", ends=[2179, 2173],
             points=[[-73.48,7.95,1225.89],[-72.25,-.37,1224.89]])


def options():
    return dict(fill=REQUEST, projection=dict(axis=[-.28, 1, -.15], reach=32), strokes=[CLOSE],
                soften=True, elevation=dict(seedHandles=HANDLES), reduce=False)
