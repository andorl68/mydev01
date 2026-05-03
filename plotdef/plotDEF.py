import os
import sys
import matplotlib.pyplot as plt
import matplotlib.patches as patches

visioFillColor = "77,72,242"
visioTransparency = "80%"

lefDir = "nolef"
abortNow = False
defDir = "def/"
vbaFile = []
vbaSeg = 0
vbaLine = 0
csvFile = []
dimScale_c = 3.0/(76*1000)


class coord:
    def __init__(self, x, y ):
        self.x = x
        self.y = y
    def __add__(self, o):
        return coord(self.x + o.x, self.y + o.y)
    def __sub__(self, o):
        return coord(self.x - o.x, self.y - o.y)

class defDB:
    def __init__(self, name = ""): 
        self.name = name
        self.inst = "noname"
        self.dim = coord(-1.0,-1.0)
        self.pos = coord(-1.0,-1.0)
        self.ori = "U"
        self.corners = []
        self.subp = []

def FlipRotate(prtn):
    match prtn.ori:    
        case 'N':
            pass
        case 'E':
            for s in prtn.subp:
                tmp = s.pos.x
                s.pos.x = s.pos.y
                s.pos.y = prtn.dim.x - tmp - s.dim.y
            for c in prtn.corners:
                tmp = c.x
                c.x = c.y
                c.y = prtn.dim.x - tmp
            tmp = prtn.dim.x
            prtn.dim.x = prtn.dim.y
            prtn.dim.y = tmp
        case 'S':
            for s in prtn.subp:
                s.pos.x = prtn.dim.x - s.pos.x -s.dim.x
                s.pos.y = prtn.dim.y - s.pos.y -s.dim.y
            for c in prtn.corners:
                c.x = prtn.dim.x - c.x
                c.y = prtn.dim.y - c.y
        case 'W':
            for s in prtn.subp:
                tmp = s.pos.y
                s.pos.y = s.pos.x
                s.pos.x = prtn.dim.y - tmp - s.dim.x
            for c in prtn.corners:
                tmp = c.y
                c.y = c.x
                c.x = prtn.dim.y - tmp
            tmp = prtn.dim.x
            prtn.dim.x = prtn.dim.y
            prtn.dim.y = tmp
        case 'FN':
            for s in prtn.subp:
                s.pos.x = prtn.dim.x - s.pos.x - s.dim.x
            for c in prtn.corners:
                c.x = prtn.dim.x - c.x
        case 'FE':
            for s in prtn.subp:
                tmp = s.pos.x
                s.pos.x = prtn.dim.y - s.pos.y - s.dim.x
                s.pos.y = prtn.dim.x - tmp - s.dim.y
            for c in prtn.corners:
                tmp = c.x
                c.x = prtn.dim.y - c.y
                c.y = prtn.dim.x - tmp
            tmp = prtn.dim.x
            prtn.dim.x = prtn.dim.y
            prtn.dim.y = tmp
        case 'FS':
            for s in prtn.subp:
                s.pos.y = prtn.dim.y - s.pos.y - s.dim.y
            for c in prtn.corners:
                c.y = prtn.dim.y - c.y
        case 'FW':
            for s in prtn.subp:
                tmp = s.pos.y
                s.pos.y = s.pos.x
                s.pos.x = tmp
            for c in prtn.corners:
                tmp = c.y
                c.y = c.x
                c.x = tmp
            tmp = prtn.dim.x
            prtn.dim.x = prtn.dim.y
            prtn.dim.y = tmp
        case _:
            print('Nothing sensible found for orientation for partition %s' % (prtn.name))
    return prtn

def ParseDef(pname): 
    fname = defDir +pname + ".def"
    designFound = 'false'
    compRegion = 'false'
    if os.path.isfile(fname):
        with open(fname, 'r') as fp:
            prtn = defDB(pname)
            for lnbr,inLine in enumerate(fp):
                inLine = inLine.replace("\\(", "_")
                inLine = inLine.replace("\\)", "")
                inLine = inLine.replace("\\/", "/")
                inLine = inLine.replace("(", "( ")
                inLine = inLine.replace(")", " )")
                inLine = inLine.replace("  ", " ")
                inFields = inLine.split(' ')

                if (inFields[0] == 'DESIGN') and (designFound == 'false'):
                    designFound = 'true'
                    prtn.name = inFields[1]
                if inFields[0] == "UNITS":
                    dimScale = dimScale_c/int(inFields[3])
                    
                if inFields[0] == 'DIEAREA':
                    if inLine.count('(') == 2:
                        inFields.insert(5, ')')
                        inFields.insert(5, '0.0')
                        inFields.insert(5, inFields[8])
                        inFields.insert(5, '(')
                        inFields.insert(13, ')')
                        inFields.insert(13, inFields[11])
                        inFields.insert(13, '0.0')
                        inFields.insert(13, '(')
                    xmin = 999999
                    xmax = 0
                    ymin = 999999
                    ymax = 0
                    for p in range(2,(len(inFields)-2)-1, 4):
                        prtn.corners.append(coord(float(inFields[p])*dimScale, float(inFields[p+1])*dimScale))
                        if prtn.corners[-1].x > xmax:
                            xmax = prtn.corners[-1].x
                        if prtn.corners[-1].x < xmin:
                            xmin = prtn.corners[-1].x
                        if prtn.corners[-1].y > ymax:
                            ymax = prtn.corners[-1].y
                        if prtn.corners[-1].y < ymin:
                            ymin = prtn.corners[-1].y
                    prtn.dim.x = xmax - xmin
                    prtn.dim.y = ymax - ymin  
                if inFields[0] == 'COMPONENTS':
                    compRegion = 'true'
                else:
                    if any('END' in s1 for s1 in inFields):
                        if any('COMPONENTS' in s2 for s2 in inFields):
                            compRegion = 'false'
                    if compRegion == 'true':
                        if inFields[1] == '-' and (inFields[5] == 'FIXED' or inFields[5] == 'PLACED' or inFields[5] == 'COVER'):
                            if inFields[2].count("/mem") > 0:
                                if readMem: 
                                    subpTest = (ParseLef(inFields[3]))
                                else:
                                    subpTest = None
                            else:
                                subpTest = ParseDef(inFields[3])    
                            if (subpTest != None): 
                                prtn.subp.append(subpTest)
                                prtn.subp[-1].pos.x = float(inFields[7])*dimScale
                                prtn.subp[-1].pos.y = float(inFields[8])*dimScale
                                prtn.subp[-1].ori = str(inFields[10])
                                if prtn.subp[-1].ori.find('\n') > 0:
                                    prtn.subp[-1].ori = prtn.subp[-1].ori[0:-1]
                                if inFields[2].count("/mem") > 0:
                                    prtn.subp[-1].inst = ""
                                    prtn.subp[-1].name = ""
                                else:
                                    prtn.subp[-1].inst = str(inFields[2])[str(inFields[2]).rfind('/')+1:]
            fp.close()
            return prtn

def ParseLef(pname): 
    fname = lefDir +pname + ".lef"
    if os.path.isfile(fname):
        with open(fname, 'r') as fp:
            prtn = defDB(pname)
            for lnbr,inLine in enumerate(fp):
                inFields = inLine.split(' ')
                while '' in inFields:
                    inFields.remove('')
                if inFields[0] == "SIZE":
                    prtn.corners.append(coord(0.0, 0.0))
                    prtn.corners.append(coord(float(inFields[1])*dimScale_c, 0.0)) 
                    prtn.corners.append(coord(float(inFields[1])*dimScale_c, float(inFields[3])*dimScale_c))
                    prtn.corners.append(coord(0.0, float(inFields[3])*dimScale_c))
                    prtn.dim = coord(float(inFields[1])*dimScale_c, float(inFields[3])*dimScale_c)
        fp.close()
        return prtn

def PushOri(prtn):
    match prtn.ori: 
        case 'N':
            pRot = 0;
            pFlip = False
        case 'E':
            pRot = 1
            pFlip = False
        case 'S':
            pRot = 2
            pFlip = False
        case 'W':
            pRot = 3
            pFlip = False
        case 'FN':
            pRot = 0;
            pFlip = True
        case 'FE':
            pRot = 1
            pFlip = True
        case 'FS':
            pRot = 2
            pFlip = True
        case 'FW':
            pRot = 3
            pFlip = True
        case _:
            print("Bad orientation for partition %s" % (prtn.name))
            return

    oriVec = ['N', 'E', 'S', 'W', 'FN', 'FE', 'FS', 'FW']
    if len(prtn.subp) > 0: 
        for s in prtn.subp:
            match s.ori: 
                case 'N':
                    sRot = 0
                    sFlip = False                
                case 'E':
                    sRot = 1
                    sFlip = False                
                case 'S':
                    sRot = 2
                    sFlip = False                
                case 'W':
                    sRot = 3
                    sFlip = False                
                case 'FN':
                    sRot = 0
                    sFlip = True
                case 'FE':
                    sRot = 1
                    sFlip = True
                case 'FS':
                    sRot = 2
                    sFlip = True
                case 'FW':
                    sRot = 3
                    sFlip = True
                case _:
                    print("Bad orientation for sub-partition %s in %s" % (s.inst, prtn.name))
                    continue
            tmp  = oriVec[((sFlip and not(pFlip)) or (not(sFlip) and pFlip))*4 + (pRot + sRot) % 4]

            s.ori  = tmp
            PushOri(s)
    prtn = FlipRotate(prtn)

def GenHeader():
    vbaFile.append("Sub DrawDEF_0()\n" + "\n" + "'Enable diagram services\n" + "    Dim DiagramServices As Integer\n" +
                "    DiagramServices = ActiveDocument.DiagramServicesEnabled\n" +
                "    ActiveDocument.DiagramServicesEnabled = visServiceVersion140 + visServiceVersion150\n" + 
                "    Dim UndoScopeID1 As Long\n" + 
                "    Application.ActivePage.PageSheet.CellsSRC(visSectionObject, visRowPage, visPageScale).FormulaU = \"50 m\"\n" +
                "    Application.ActivePage.PageSheet.CellsSRC(visSectionObject, visRowPage, visPageDrawScaleType).FormulaU = \"4\"\n" +
                "    Application.ActivePage.PageSheet.CellsSRC(visSectionObject, visRowPage, visPageScale).FormulaU = \"50000 mm\"\n" +
                "    Application.ActivePage.PageSheet.CellsSRC(visSectionObject, visRowPage, visPageDrawingScale).FormulaU = \"1000 mm\"\n" +
                "    Application.EndUndoScope UndoScopeID12, True\n")


def DrawPrtn(prtn, offset):
    global vbaLine
    global vbaSeg
    if prtn != None:
        for b in prtn.subp: 
            if b != None:
                DrawPrtn(b, offset + b.pos)
                if vbaLine > 1000:
                    vbaFile.append("End Sub\n")
                    vbaLine = 0
                    vbaSeg += 1
                    vbaFile.append("Sub DrawDEF_%d()\n" % (vbaSeg))
                    vbaLine += 1
                if len(b.corners) > 0:
                    vbaFile.append("    Set block_%s = ActivePage.DrawLine(%s, %s, %s, %s)\n" % (b.name, offset.x+b.pos.x, offset.y+b.pos.y,offset.x+b.pos.x+b.dim.x, offset.y+b.pos.y))
                    vbaFile.append("    UndoScopeID1 = Application.BeginUndoScope(\"Add Segment\")\n")
                    vbaFile.append("    block_%s.DrawLine %s, %s, %s, %s\n" % (b.name, b.dim.x, 0, b.dim.x, b.dim.y))
                    vbaFile.append("    Application.EndUndoScope UndoScopeID1, True\n")
                    vbaLine += 4
                    for rownr, coords in enumerate(b.corners):
                        if rownr == 0:
                            vbaFile.append("    block_%s.AddRow visSectionFirstComponent, %d, visTagMoveTo\n" % (b.name, rownr+4))
                        else:
                            vbaFile.append("    block_%s.AddRow visSectionFirstComponent, %d, visTagLineTo\n" % (b.name, rownr+4))
                        vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 0).FormulaU = \"%s\"\n" % (b.name, rownr+4, coords.x))
                        vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 1).FormulaU = \"%s\"\n" % (b.name, rownr+4, coords.y))
                        vbaLine += 3
                    vbaFile.append("    block_%s.AddRow visSectionFirstComponent, %d, visTagLineTo\n" % (b.name, rownr+5))
                    vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 0).FormulaU = \"%s\"\n" % (b.name, rownr+5, b.corners[0].x))
                    vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 1).FormulaU = \"%s\"\n" % (b.name, rownr+5, b.corners[0].y))
                    vbaFile.append("    block_%s.DeleteRow visSectionFirstComponent, 3\n" % (b.name))
                    vbaFile.append("    block_%s.DeleteRow visSectionFirstComponent, 2\n" % (b.name))
                    vbaFile.append("    block_%s.DeleteRow visSectionFirstComponent, 1\n" % (b.name))
                    vbaFile.append("    block_%s.Text=\"%s\" \n" % (b.name, b.inst))
                    vbaFile.append("    block_%s.SendToBack\n" % (b.name))
                    vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, 0, 0).FormulaU = \"FALSE\"\n" % (b.name))
                    vbaFile.append("    block_%s.CellsSRC(visSectionObject, visRowFill, visFillForegnd).FormulaU = \"THEMEGUARD(RGB(%s))\"\n" % (b.name, visioFillColor))
                    vbaFile.append("    block_%s.CellsSRC(visSectionObject, visRowFill, visFillForegndTrans).FormulaU = \"%s\"\n" % (b.name, visioTransparency)) 
                    vbaFile.append("    block_%s.CellsSRC(visSectionObject, visRowText, visTxtBlkBkgnd).FormulaU = \"0\"\n" % (b.name))
                    vbaFile.append("    block_%s.CellsSRC(visSectionCharacter, 0, visCharacterColor).FormulaU = \"THEMEGUARD(RGB(255,255,255))\"\n" % (b.name))
                    vbaLine += 13


def DrawTop():
    global vbaLine
    vbaFile.append("    Set block_%s = ActivePage.DrawLine(%s, %s, %s, %s)\n" % (partitions.name, partitions.pos.x, partitions.pos.y,partitions.pos.x+partitions.dim.x, partitions.pos.y))
    vbaFile.append("    UndoScopeID1 = Application.BeginUndoScope(\"Add Segment\")\n")
    vbaFile.append("    block_%s.DrawLine %s, %s, %s, %s\n" % (partitions.name, partitions.dim.x, 0, partitions.dim.x, partitions.dim.y))
    vbaFile.append("    Application.EndUndoScope UndoScopeID1, True\n")
    vbaLine += 4
    for rownr, coords in enumerate(partitions.corners):
        if rownr == 0:
            vbaFile.append("    block_%s.AddRow visSectionFirstComponent, %d, visTagMoveTo\n" % (partitions.name, rownr+4))
        else:
            vbaFile.append("    block_%s.AddRow visSectionFirstComponent, %d, visTagLineTo\n" % (partitions.name, rownr+4))
        vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 0).FormulaU = \"%s\"\n" % (partitions.name, rownr+4, coords.x))
        vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 1).FormulaU = \"%s\"\n" % (partitions.name, rownr+4, coords.y))
        vbaLine += 3
    vbaFile.append("    block_%s.AddRow visSectionFirstComponent, %d, visTagLineTo\n" % (partitions.name, rownr+5))
    vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 0).FormulaU = \"%s\"\n" % (partitions.name, rownr+5, partitions.corners[0].x))
    vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, %d, 1).FormulaU = \"%s\"\n" % (partitions.name, rownr+5, partitions.corners[0].y))
    vbaFile.append("    block_%s.DeleteRow visSectionFirstComponent, 3\n" % (partitions.name))
    vbaFile.append("    block_%s.DeleteRow visSectionFirstComponent, 2\n" % (partitions.name))
    vbaFile.append("    block_%s.DeleteRow visSectionFirstComponent, 1\n" % (partitions.name))
    vbaFile.append("    block_%s.Text=\"%s\" \n" % (partitions.name, partitions.name))
    vbaFile.append("    block_%s.SendToBack\n" % (partitions.name))
    vbaFile.append("    block_%s.CellsSRC(visSectionFirstComponent, 0, 0).FormulaU = \"FALSE\"\n" % (partitions.name))
    vbaLine += 9


def GenFooter():
    vbaFile.append( 
        "    For Each shp In Visio.ActivePage.Shapes\n" + 
        "       shp.CellsSRC(visSectionCharacter, 0, visCharacterSize).FormulaU = \"2 pt\"\n" + 
        "       shp.CellsSRC(visSectionObject, visRowLine, visLineWeight).FormulaU = \"0.25 pt\"\n" + 
        "       shp.CellsSRC(visSectionObject, visRowText, visTxtBlkLeftMargin).FormulaU =\"0 pt\"\n" +
        "       shp.CellsSRC(visSectionObject, visRowText, visTxtBlkRightMargin).FormulaU =\"0 pt\"\n" +
        "       shp.CellsSRC(visSectionObject, visRowText, visTxtBlkTopMargin).FormulaU =\"0 pt\"\n" +
        "       shp.CellsSRC(visSectionObject, visRowText, visTxtBlkBottomMargin).FormulaU =\"0 pt\"\n" +
        "    Next\n")
    vbaFile.append("    'Restore diagram services\n")
    vbaFile.append("    ActiveDocument.DiagramServicesEnabled = DiagramServices\n")
    vbaFile.append("End Sub\n")

def PlotPrtn(prtn, offset): 
    global ax
    for subp in prtn.subp: 
        PlotPrtn(subp, offset + prtn.pos)
    vrtcs = []
    for c in prtn.corners: 
        vrtcs.append((c.x + prtn.pos.x + offset.x, c.y + prtn.pos.y + offset.y))
    ax.add_patch(patches.Polygon(vrtcs, edgecolor='black', facecolor='mediumblue', alpha=0.3))
    if pName: 
        ax.text(prtn.pos.x + offset.x + prtn.dim.x/2, prtn.pos.y + offset.y + prtn.dim.y/2, prtn.name, fontsize=6, ha='center', va='center', color='white')

def AddPartToCsv(prtn, offset, hier_ref):
    for ix,subp in enumerate(prtn.subp): 
        AddPartToCsv(subp, offset + prtn.pos, hier_ref + "." + f"{ix}")
    csvFile.append(f"{hier_ref}, {prtn.name}, {prtn.pos.x+offset.x}, {prtn.pos.y+offset.y}, {prtn.dim.x}, {prtn.dim.y}, ") 
    for c in prtn.corners: 
        csvFile.append(f"{c.x + prtn.pos.x + offset.x} , {c.y + prtn.pos.y + offset.y}, ")
    csvFile.append("\n")
    

def CountPartitions(prtn):
    pCount = 0
    for p in prtn.subp: 
        pCount = pCount + CountPartitions(p)
    pCount = pCount + len(prtn.subp)
    return pCount


if "--lefdir" in sys.argv: 
    lefDir = sys.argv[sys.argv.index("--lefdir")+1]
    if not(os.path.isdir(lefDir)):
        print("--mem ignored since lef directory not found")
    

if "--defdir" in sys.argv: 
    defDir = sys.argv[sys.argv.index("--defdir")+1]
    if not(os.path.isdir(defDir)):
        print("DEF directory not found, aborting")
        abortNow = True

if "--mem" in sys.argv:
    if lefDir == "nolef":
        print("--mem ignored since --lefdir missing")
        readMem = False
    else:
        readMem = True
else:
    readMem = False


pName = "--pnames" in sys.argv
indef = defDir + sys.argv[1]
vbaFileName = indef[indef.rfind('/')+1:] + ".bas"
csvFileName = indef[indef.rfind('/')+1:] + ".csv"


if "--help" in sys.argv:
    print("Usage: plotDEF.py <top-partition-name> [--pyplot] [--visio] [--csv] [--mem] [--defdir <directory path>] [--lefdir <directory path>] [--pnames]")
    print("The .def file names must be only the partition name with the .def extension.")
    print("\nOptions:\n\t--pyplot\tPlots the floorplan using pyplot library\n\t--visio\t\tGenerates Visio VBA macro to be imported into Visio\n\t--csv\t\tGenerates CSV file to be imported in to Excel for development status based formatting\n\t--defdir\tDirectory where all .def files are expected.\n\t\t\tIf omitted expected directory is ./def/\n\t--lefdir\tDirectory where all .lef files for memory macros are expected.\n\t\t\tIf omitted no memory macros are included (--mem option is ignored)\n\t--mem\t\tIncludes memory macros in the plot\n\t--pnames\tIncludes partion names in the plot")
    print()
    abortNow = True

if not(abortNow):
    partitions = ParseDef(sys.argv[1])
    partitions.pos = coord(0,0)
    partitions.ori = 'N'
    PushOri(partitions)
    print('%s top level partitions found.\nTotal number of partitions found: %s' % (len(partitions.subp), CountPartitions(partitions)))

    if "--visio" in sys.argv:
        GenHeader()
        DrawPrtn(partitions, coord(0,0))
        DrawTop()
        GenFooter()
        mainproc = []
        mainproc.append("Sub DrawDef()\n")
        for p in range(vbaSeg+1):
            mainproc.append("    DrawDef_%d\n" % (p))
        mainproc.append("End Sub\n")
        with open("%s" % (vbaFileName), 'w') as wf:
            wf.writelines(mainproc)       
            wf.writelines(vbaFile)

    if "--csv" in sys.argv:
        AddPartToCsv(partitions, coord(0, 0), "0")
        with open("%s" % (csvFileName), 'w') as wf:       
            wf.writelines(csvFile)


    if "--pyplot" in sys.argv:
        fig, ax = plt.subplots()
        PlotPrtn(partitions, coord(0,0))    
        ax.set_xlim(0, partitions.dim.x)
        ax.set_ylim(0, partitions.dim.y)
        ax.set_aspect('equal', 'box')
        ax.axis('off')
    #    pFormat = "svg"
    #    plt.savefig(f"{partitions.name}.{pFormat}", format=pFormat)
        plt.show()




    
