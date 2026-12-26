"""
STS Rating
"""

__version__ = "14.2"


import datetime
import getopt
import os
import subprocess
import sys
import time
import timeit
from contextlib import nullcontext

# Constants
UCI = 0
WB = 1
MS_TIME_BUFFER = 20
APP_NAME = "STS Rating"
APP_NAME_VERSION = APP_NAME + " v" + __version__
STS_ID = [
    "STS(v1.0)",
    "STS(v2.2)",
    "STS(v3.0)",
    "STS(v4.0)",
    "STS(v5.0)",
    "STS(v6.0)",
    "STS(v7.0)",
    "STS(v8.0)",
    "STS(v9.0)",
    "STS(v10.0)",
    "STS(v11.0)",
    "STS(v12.0)",
    "STS(v13.0)",
    "STS(v14.0)",
    "STS(v15.0)",
]
STS_TITLE = [
    "Undermining",
    "Open Files and Diagonals",
    "Knight Outposts",
    "Square Vacancy",
    "Bishop vs Knight",
    "Re-Capturing",
    "Offer of Simplification",
    "Advancement of f/g/h Pawns",
    "Advancement of a/b/c Pawns",
    "Simplification",
    "Activity of the King",
    "Center Control",
    "Pawn Play in the Center",
    "Queens and Rooks to the 7th rank",
    "Avoid Pointless Exchange",
]


# Global result file name
resultFN = "STS_Rating.txt"


def delete_file(input_fn):
    """Delete fn file if it exists"""
    if os.path.isfile(input_fn):
        os.remove(input_fn)


def ShowPlatform(title):
    """Show hardware"""
    print(title)


def get_score_percent_key(item):
    """Sort time"""
    return item[3]


def count_positions(fname):
    """Returns number of lines in a file."""
    with open(fname, encoding="utf-8") as file_obj:
        return sum(1 for _ in file_obj)


def usage():
    print("Usage:")
    print("program -f <epdfile> -e <engname> -t <numthreads> --movetime <timeinms>")
    print("\nOptions:")
    print("-f or --file <string value>, for epd file input")
    print("-e or --engine <string value>, name of engine")
    print("-h or --hash <integer value>, hash size in MB, default is 32 MB")
    print("-t or --threads <integer value>, for threads, Cores and Max CPUs setting")
    print("--movetime <integer value>, time in ms, default is 1000ms")
    print("--log, save engine log")
    print("--getrating, calculate CCRL 40/4 rating estimate for uci engines only")
    print("--mps <integer value>, moves per session for winboard engines")
    print("--tc <integer value in minutes or mm:ss>, timce control for winboard engines")
    print("--st <integer or float value>, for winboard engines and")
    print("  search time in seconds, can be 1.2 or 1")
    print("--proto <string, uci or wb>, protocol the engine supports")
    print("--san, will read engine move in SAN format, only for WB engines")
    print("--contempt, for uci engines that supports such option")
    print("--maxpoint, the max point in the position, default is 10")

    print("\nExample:")
    print("Ex1. Analyze test.epd with 2 threads and 128 MB hash, at 3s/pos using sf 6.exe")
    print('STS_Rating -f test.epd -e "sf 6.exe" -h 128 -t 2 --movetime 3000\n')

    print("Ex2. Analyze all sts.epd to get CCRL 40/4 rating estimate of engine sf6.exe")
    print('STS_Rating -f "all sts.epd" -e sf6.exe -h 128 --getrating\n')


def analyze_pos(
    inFile,
    engineName,
    hashv,
    threadsv,
    stime,
    debug,
    numberOfPositions,
    bCalculateRating,
    nRatingAnaTime,
    proto,
    sWBtc,
    nWBmps,
    nSt,
    optionSan,
    contemptOption,
    maxPoints,
):
    """Analyze positions"""

    # nSt is an integer by default

    # Proto 0 for uci, 1 for winboard
    if bCalculateRating:
        if proto:
            stime = nRatingAnaTime
        else:
            stime = nRatingAnaTime
        threadsv = 1

    newEng = engineName[0:-4]
    logfn = newEng + "_stslog.txt"
    logNotSolved = newEng + "_notSolved.epd"

    # simplify time if this is wb
    minutePart = 0
    secondPart = 0
    incPart = 0

    if proto and sWBtc != "None":
        if ":" in sWBtc:
            bt = sWBtc.split(":")
            minPart = bt[0]
            minutePart = int(minPart)
            secPart = bt[1]
            secondPart = int(secPart)
        else:
            minutePart = int(sWBtc)

    if debug:
        delete_file(logfn)
        delete_file(logNotSolved)
    with open(logfn, "w") if debug else nullcontext() as logfnFO:
        return _analyze_pos(
            inFile,
            engineName,
            hashv,
            threadsv,
            stime,
            debug,
            numberOfPositions,
            bCalculateRating,
            proto,
            nWBmps,
            nSt,
            optionSan,
            contemptOption,
            maxPoints,
            minutePart,
            secondPart,
            incPart,
            logfn,
            logNotSolved,
            logfnFO,
        )


def _analyze_pos(
    inFile,
    engineName,
    hashv,
    threadsv,
    stime,
    debug,
    numberOfPositions,
    bCalculateRating,
    proto,
    nWBmps,
    nSt,
    optionSan,
    contemptOption,
    maxPoints,
    minutePart,
    secondPart,
    incPart,
    logfn,
    logNotSolved,
    logfnFO,
):
    # Run engine
    p = subprocess.Popen(
        engineName,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        universal_newlines=True,
        bufsize=1,
    )
    print("Starting engine " + engineName + " ...")

    if debug:
        logfnFO.write("Starting engine " + engineName + " ...\n")

    waitTime = 30
    if proto == WB:
        if debug:
            print(f"Set wait time to {int(waitTime)}s")
            logfnFO.write(f"Set wait time to {int(waitTime)}s\n")
        p.stdin.write("xboard\n")
    else:
        p.stdin.write("uci\n")

    if debug:
        if proto == WB:
            print(">> xboard")
            logfnFO.write(">> xboard\n")
        else:
            # print '>> uci'
            logfnFO.write(">> uci\n")

    ENG_ID_NAME = "engine name"

    # Parse winboard engine output
    if proto == WB:
        bSupportSetboard = False
        wbt1 = time.perf_counter()
        ENG_ID_NAME = engineName[:-4]
        ENG_ID_NAME = ENG_ID_NAME.strip()

        p.stdin.write("protover 2\n")
        if debug:
            print(">> protover 2")
            logfnFO.write(">> protover 2\n")

        # Parse engine output
        for eline in iter(p.stdout.readline, ""):
            eline = eline.strip()

            # Print in console
            if debug:
                print(f"<< {eline!s}")

            if debug:
                logfnFO.write("<< " + eline + "\n")
            if "done=0" in eline:
                print("Receive done=0")
                waitTime = waitTime * 3
                print(f"Increase wait time to {int(waitTime)}s")
                if debug:
                    logfnFO.write("Received done=0\n")
                    logfnFO.write(f"Increase wait time to {int(waitTime)}s\n")
            if "setboard=1" in eline:
                bSupportSetboard = True
                if debug:
                    print("Received setboard=1")
                    logfnFO.write("Received setboard=1\n")
            if "done=1" in eline:
                if debug:
                    print("Received done=1")
                    print("Stop parsing engine init output")
                    logfnFO.write("Received done=1\n")
                    logfnFO.write("Stop parsing engine init output\n")
                break
            # Check if we exceed wait time
            wbt2 = time.perf_counter()
            tdiff = wbt2 - wbt1
            if tdiff > waitTime:
                if debug:
                    print(f"Did not received done=1 after {int(waitTime)}s")
                    print("Stop parsing engine init output")
                    with open(logfn, "a") as f:
                        f.write(f"Did not received done=1 after {int(waitTime)}s\n")
                        f.write("Stop parsing engine init output\n")
                break

        # Exit if winboard engine does not support setboard command
        if not bSupportSetboard:
            p.stdin.write("quit\n")
            p.stdin.close()
            p.communicate()

            if debug:
                with open(logfn, "a") as f:
                    f.write("setboard command is not supported\n")
                    f.write("quit engine\n")

            print("setboard command is not supported")
            print("quit the engine")
            return

        p.stdin.write("post\n")
        p.stdin.write("new\n")
        p.stdin.write("hard\n")
        p.stdin.write("easy\n")
        if debug:
            with open(logfn, "a") as f:
                f.write(">> post\n")
                f.write(">> new\n")
                f.write(">> hard\n")
                f.write(">> easy\n")

    else:  # Uci
        for eline in iter(p.stdout.readline, ""):
            eline = eline.strip()
            if debug:
                # print '<< %s' % eline
                logfnFO.write("<< " + eline + "\n")

            if "id name" in eline:
                ENG_ID_NAME = eline.strip()
                ENG_ID_NAME = ENG_ID_NAME.split(" ")
                ENG_ID_NAME = " ".join(ENG_ID_NAME[2:])
                ENG_ID_NAME = ENG_ID_NAME.strip()
                print(f"id name: {ENG_ID_NAME!s}\n\n")
            if "uciok" in eline:
                break

        # Validate hash value
        if hashv < 1:
            hashv = 16
        elif hashv > 16000:
            hashv = 16000
        p.stdin.write("setoption name Hash value " + str(hashv) + "\n")
        if debug:
            logfnFO.write(">> setoption name Hash value " + str(hashv) + "\n")

        p.stdin.write("setoption name Contempt value " + str(contemptOption) + "\n")
        if debug:
            logfnFO.write(">> setoption name Contempt value " + str(contemptOption) + "\n")

        # Validate num threads
        if threadsv < 1:
            threadsv = 1
        elif threadsv > 16:
            threadsv = 16

        # Set threads, cores and max cpus
        p.stdin.write("setoption name Threads value " + str(threadsv) + "\n")
        if debug:
            logfnFO.write(">> setoption name Threads value " + str(threadsv) + "\n")

        p.stdin.write("setoption name Cores value " + str(threadsv) + "\n")
        if debug:
            logfnFO.write(">> setoption name Cores value " + str(threadsv) + "\n")

        p.stdin.write("setoption name Max CPUs value " + str(threadsv) + "\n")
        if debug:
            logfnFO.write(">> setoption name Max CPUs value " + str(threadsv) + "\n")
            logfnFO.write("\n")

    ResultData = []

    timeStart = time.perf_counter()

    for idItem in STS_ID:
        pos_num = 0
        score = 0
        bmCnt = 0

        with open(inFile, "r") as inFO:

            # 1b1r4/3rkp2/p3p2p/4q3/P5P1/2RBP3/P1Q4P/1R3K2 b - - bm Ba7;\
            # c0 "Ba7=10, Qf6+=3, a5=3, h5=5";\
            # id "STS(v2.2) Open Files and Diagonals.001";\
            # c7 "Ba7 Qf6+ a5 h5";
            # c8 "10 3 3 5";\
            # c9 "b8a7 e5f6 a6a5 h6h5";

            for line in inFO:

                scoreList = []
                mvList = []

                etime = 0
                escore = -32767
                emate = 1000
                esdepth = 0
                emdepth = 0
                fifty = 0
                move_num = 1

                pos = line.strip()

                idt = pos.split(" ")
                i = idt.index("id")
                idv = idt[i + 1]
                idv = idv.strip()
                idv = idv[1:]
                idv = idv.strip()

                if idItem != idv:
                    continue

                pos_num += 1

                a = pos.split(" ")
                fen = " ".join(a[0:4])

                fen = fen + " " + str(fifty) + " " + str(move_num)

                # Show console progress
                print(f"Id: {idItem!s}, Position: {int(pos_num)} \r"),

                # Get score in c8
                if "c8" in pos:
                    a = pos.split(" ")
                    i = a.index("c8")
                    c8Val = ""
                    c8Val = " ".join(a[i + 1 :])
                    c8Val = c8Val.split(";")
                    c8Val = c8Val[0]
                    c8Val = c8Val[1:-1]  # Remove head " and tail "
                    c8Val = c8Val.strip()
                    i = c8Val.split(" ")
                    for item in i:
                        val = item.strip()
                        scoreList.append(int(val))

                # Save the epd moves, can be san or lan
                if optionSan:
                    if "c7" in pos:
                        a = pos.split(" ")
                        i = a.index("c7")
                        c7Val = ""
                        c7Val = " ".join(a[i + 1 :])
                        c7Val = c7Val.split(";")
                        c7Val = c7Val[0]
                        c7Val = c7Val[1:-1]  # Remove head " and tail "
                        c7Val = c7Val.strip()
                        i = c7Val.split(" ")
                        for item in i:
                            mv = item.strip()
                            mvList.append(mv)
                else:
                    if "c9" in pos:
                        a = pos.split(" ")
                        i = a.index("c9")
                        c9Val = ""
                        c9Val = " ".join(a[i + 1 :])
                        c9Val = c9Val[1:-2]  # Remove head " and tails " and ;
                        c9Val = c9Val.strip()
                        i = c9Val.split(" ")
                        for item in i:
                            mv = item.strip()
                            mvList.append(mv)

                # Log
                if debug:
                    logfnFO.write(f"Pos {int(pos_num)}\n")
                    logfnFO.write(f"{pos!s}\n\n")

                assert emate == 1000
                assert escore == -32767

                # Send commands
                if proto:
                    p.stdin.write("new\n")
                    p.stdin.write("setboard " + fen + "\n")
                    if debug:
                        logfnFO.write(f"{datetime.datetime.now().isoformat()!s} >> new\n")
                        logfnFO.write(
                            f"{datetime.datetime.now().isoformat()!s} >> setboard {fen!s}\n"
                        )

                    if nSt:
                        if isinstance(nSt, int):
                            p.stdin.write(f"st {int(nSt)}\n")
                        else:
                            p.stdin.write(f"st {float(nSt):.1f}\n")
                    else:
                        nInc = 0
                        nTime = 0
                        if secondPart == 0:
                            p.stdin.write(f"level {int(nWBmps)} {int(minutePart)} {int(nInc)}\n")
                            nTime = minutePart * 60 * 100  # centisec
                        else:
                            p.stdin.write(
                                f"level {int(nWBmps)} {int(minutePart)}:{int(secondPart)} {int(nInc)}\n"
                            )
                            nTime = ((minutePart * 60) + secondPart) * 100  # centisec

                        p.stdin.write(f"time {int(nTime)}\n")

                    p.stdin.write("go\n")
                    if debug:
                        if nSt:
                            if isinstance(nSt, int):
                                logfnFO.write(
                                    f"{datetime.datetime.now().isoformat()!s} >> st {int(nSt)}\n"
                                )
                            else:
                                logfnFO.write(
                                    f"{datetime.datetime.now().isoformat()!s} >> st {float(nSt):.1f}\n"
                                )
                        else:
                            if secondPart == 0:
                                logfnFO.write(
                                    f"{datetime.datetime.now().isoformat()!s} >> level {int(nWBmps)} {int(minutePart)} {int(nInc)}\n"
                                )
                            else:
                                logfnFO.write(
                                    f"{datetime.datetime.now().isoformat()!s} >> level {int(nWBmps)} {int(minutePart)}:{int(secondPart)} {int(nInc)}\n"
                                )

                            logfnFO.write(
                                f"{datetime.datetime.now().isoformat()!s} >> time {int(nTime)}\n"
                            )

                        logfnFO.write(f"{datetime.datetime.now().isoformat()!s} >> go\n")

                else:
                    p.stdin.write("isready\n")
                    if debug:
                        logfnFO.write(f"{datetime.datetime.now().isoformat()!s} >> isready\n")

                    for rline in iter(p.stdout.readline, ""):
                        rline = rline.strip()
                        if debug:
                            logfnFO.write(f"{datetime.datetime.now().isoformat()!s} << {rline!s}\n")

                        if "readyok" in rline:
                            break

                    p.stdin.write("ucinewgame\n")
                    if debug:
                        logfnFO.write(f"{datetime.datetime.now().isoformat()!s} >> ucinewgame\n")
                        logfnFO.write(
                            f"{datetime.datetime.now().isoformat()!s} >> position fen {fen!s}\n"
                        )

                    p.stdin.write("position fen " + fen + "\n")
                    p.stdin.write("go movetime " + str(stime) + "\n")

                    if debug:
                        logfnFO.write(
                            f"{datetime.datetime.now().isoformat()!s} >> go movetime {str(stime)!s}\n"
                        )

                # PARSE ENGINE OUTPUT
                for eline in iter(p.stdout.readline, ""):

                    eline = eline.strip()

                    if proto:
                        if debug:
                            logfnFO.write(
                                f"{datetime.datetime.now().isoformat()!s} << {eline.strip()!s}\n"
                            )
                        if (
                            "move" in eline
                            and "increment" not in eline
                            and "moves_left" not in eline
                            and "time" not in eline
                            and "TOURNAMENT" not in eline
                            and "white" not in eline
                            and "black" not in eline
                            and "#" not in eline
                        ):
                            a = eline.strip()
                            a = a.split(" ")
                            bm = a[1]
                            bm = bm.strip()

                            # Compare fen and engine move
                            bmFound = False

                            for i, item in enumerate(mvList):
                                if bm == item:
                                    score += scoreList[i]
                                    if i == 0:
                                        bmCnt += 1
                                        if debug:
                                            logfnFO.write("Engine best move is correct!!\n")
                                            logfnFO.write(
                                                f"Position points earned             : {int(scoreList[i])}\n"
                                            )
                                            logfnFO.write(
                                                f"Total points for this theme so far : {int(score)}/{int(maxPoints * pos_num)}\n\n"
                                            )
                                    else:
                                        if debug:
                                            logfnFO.write(
                                                "Engine best move is in alternative moves!\n"
                                            )
                                            logfnFO.write(
                                                f"Position points earned             : {int(scoreList[i])}\n"
                                            )
                                            logfnFO.write(
                                                f"Total points for this theme so far : {int(score)}/{int(maxPoints * pos_num)}\n\n"
                                            )
                                    bmFound = True
                                    break

                            if not bmFound and debug:
                                with open(logNotSolved, "a") as wrongEpdFO:
                                    wrongEpdFO.write(pos + "\n")
                                logfnFO.write(
                                    "Engine best move is not one of the solution moves??\n\n"
                                )
                                logfnFO.write(
                                    f"Total points for this theme so far : {int(score)}/{int(maxPoints * pos_num)}\n\n"
                                )

                            break
                    else:
                        if debug and ("info" in eline or "bestmove" in eline):
                            logfnFO.write(
                                f"{datetime.datetime.now().isoformat()!s} << {eline.strip()!s}\n"
                            )

                        if "time" in eline and "info" in eline:
                            a = eline.strip()
                            # print('entered time: %s' %(a))
                            a = a.split(" ")
                            i = a.index("time")
                            etime = a[i + 1].strip()
                            etime = int(etime)

                        if "score cp" in eline:
                            a = eline.strip().split(" ")
                            i = a.index("cp")
                            escore = a[i + 1].strip()
                            escore = int(escore)

                            # Get the depth
                            if "depth" in eline:
                                a = eline.strip().split(" ")
                                i = a.index("depth")
                                esdepth = a[i + 1].strip()
                                esdepth = int(esdepth)

                        elif "score mate" in eline:
                            a = eline.strip().split(" ")
                            i = a.index("mate")
                            emate = a[i + 1].strip()
                            emate = int(emate)

                            # Get the depth
                            if "depth" in eline:
                                a = eline.strip().split(" ")
                                i = a.index("depth")
                                emdepth = a[i + 1].strip()
                                emdepth = int(emdepth)

                        if "bestmove" in eline:
                            a = eline.strip()
                            a = a.split(" ")
                            bm = a[1]
                            bm = bm.strip()

                            if esdepth > emdepth:
                                emate = 1000

                            # Compare fen and engine move
                            bmFound = False

                            for i, item in enumerate(mvList):
                                if bm == item:
                                    score += scoreList[i]
                                    if i == 0:
                                        bmCnt += 1
                                        if debug:
                                            logfnFO.write("Engine best move is correct!!\n")
                                            logfnFO.write(
                                                f"Position points earned             : {int(scoreList[i])}\n"
                                            )
                                            logfnFO.write(
                                                f"Total points for this theme so far : {int(score)}/{int(maxPoints * pos_num)}\n\n"
                                            )
                                    else:
                                        if debug:
                                            logfnFO.write(
                                                "Engine best move is in alternative moves!\n"
                                            )
                                            logfnFO.write(
                                                f"Position points earned             : {int(scoreList[i])}\n"
                                            )
                                            logfnFO.write(
                                                f"Total points for this theme so far : {int(score)}/{int(maxPoints * pos_num)}\n\n"
                                            )
                                    bmFound = True
                                    break

                            if not bmFound and debug:
                                with open(logNotSolved, "a") as wrongEpdFO:
                                    wrongEpdFO.write(pos + "\n")
                                logfnFO.write(
                                    "Engine best move is not one of the solution moves??\n\n"
                                )
                                logfnFO.write(
                                    f"Total points for this theme so far : {int(score)}/{int(maxPoints * pos_num)}\n\n"
                                )

                            break  # bestmove is found

        # Save the data after given id is done
        if pos_num:
            scorePercent = 100 * float(score) / (maxPoints * pos_num)
        else:
            scorePercent = 0.0

        if debug:
            logfnFO.write(
                f"Total points for {idItem!s}: {int(score)}/{int(maxPoints * pos_num)}\n\n"
            )

        # Save the data
        ResultData.append([idItem, pos_num, score, scorePercent, bmCnt])

    # Quit the engine
    p.stdin.write("quit\n")
    p.communicate()

    timeEnd = time.perf_counter()

    # Write summary of results
    with open(resultFN, "a") as resFO:
        totalScore = 0
        totalPos = 0
        r = ResultData
        totalBm = 0

        # ResultData = ([idItem, pos_num, score, scorePercent, bmCnt])
        for item in ResultData:
            totalScore += item[2]
            totalPos += item[1]
            totalBm += item[4]

        maxScore = maxPoints * totalPos

        numPositions = count_positions(inFile)

        # Result matrix
        resFO.write(f"{APP_NAME!s} v{__version__!s}\n")
        resFO.write(f"Engine: {ENG_ID_NAME!s}\n")
        if proto == 0:  # UCI
            resFO.write(
                f"Hash: {int(hashv)}, Threads: {int(threadsv)}, time/pos: {float(stime) / 1000:.3f}s\n\n"
            )
            resFO.write(f"Number of positions in {inFile!s}: {int(numPositions)}\n")
            resFO.write(
                f"Max score = {int(numPositions)} x {int(maxPoints)} = {int(numPositions * maxPoints)}\n"
            )
        else:
            if nSt:
                resFO.write(f"Number of positions in {inFile!s}: {int(numPositions)}\n")
                resFO.write(
                    f"Max score = {int(numPositions)} x {int(maxPoints)} = {int(numPositions * maxPoints)}\n"
                )
                resFO.write(f"Estimated time/pos: {float(nSt):.3f}s\n")
            else:
                resFO.write(f"Number of positions in {inFile!s}: {int(numPositions)}\n")
                resFO.write(
                    f"Max score = {int(numPositions)} x {int(maxPoints)} = {int(numPositions * maxPoints)}\n"
                )
                resFO.write(
                    f"Estimated time/pos: {float(minutePart * 60 + secondPart) / nWBmps:.3f}s\n"
                )

        seconds = timeEnd - timeStart
        m, s = divmod(seconds, 60)
        h, m = divmod(m, 60)
        resFO.write(f"Test duration: {int(h):02d}h:{int(m):02d}m:{int(s):02d}s\n")

        at = 30  # 30ms added time
        if proto:  # WB
            if isinstance(nSt, int):
                pass
            else:
                nSt = float(nSt)

            if nSt:
                et = int(totalPos * nSt) + totalPos * at / 1000
            else:
                et = totalPos * ((minutePart * 60) + secondPart) / nWBmps + totalPos * at / 1000
        else:
            et = (totalPos * stime) / 1000 + totalPos * at / 1000
        m, s = divmod(et, 60)
        h, m = divmod(m, 60)
        resFO.write(f"Expected time to finish: {int(h):02d}h:{int(m):02d}m:{int(s):02d}s\n")
        if proto:  # winboard
            if nSt:
                if isinstance(nSt, int):
                    resFO.write(f"Command: st {int(nSt)}\n")
                else:
                    resFO.write(f"Command: st {nSt:.1f}\n")
            else:
                if secondPart:
                    resFO.write(
                        f"Command: level {int(nWBmps)} {int(minutePart)}:{int(secondPart)} {int(incPart)}\n"
                    )
                else:
                    resFO.write(f"Command: level {int(nWBmps)} {int(minutePart)} {int(incPart)}\n")

        if bCalculateRating:
            slope = 44.523
            intercept = -242.85
            if totalPos:
                sp = 100 * float(totalScore) / (maxPoints * totalPos)
                Rating = slope * sp + intercept
                resFO.write(f"STS rating: {Rating:.0f}\n")

        resFO.write("\n")

        # Keep the fixed-width text report compatible with the original STS tables.
        def write_row(label, values, fmt):
            cells = " ".join(format(value, fmt) for value in values)
            resFO.write(f"{label:>8} {cells}\n")

        themes = r[:15]
        write_row("STS ID", [*(f"STS{i}" for i in range(1, 16)), "ALL"], ">6")
        write_row("NumPos", [*(int(t[1]) for t in themes), int(totalPos)], "6d")
        write_row("BestCnt", [*(int(t[4]) for t in themes), int(totalBm)], "6d")
        write_row("Score", [*(int(t[2]) for t in themes), int(totalScore)], "6d")
        if maxScore:
            write_row(
                "Score(%)", [*(t[3] for t in themes), 100 * float(totalScore) / maxScore], "6.1f"
            )
        if bCalculateRating:
            sp = 100 * float(totalScore) / (maxPoints * totalPos)
            Rating = slope * sp + intercept
            write_row("Rating", [*(slope * t[3] + intercept for t in themes), Rating], "6.0f")

        resFO.write("\n:: STS ID and Titles ::\n")
        for i, n in enumerate(STS_TITLE):
            resFO.write(f"STS {int(i + 1):02d}: {n!s}\n")

        resFO.write("\n")

        # Top 5 sts
        # ResultData = ([idItem, pos_num, score, scorePercent, bmCnt])
        ResultDataByScorePercent = sorted(ResultData, key=get_score_percent_key, reverse=True)
        resFO.write(":: Top 5 STS with high result ::\n")
        for (
            i,
            n,
        ) in enumerate(ResultDataByScorePercent):
            idNum = n[0].split("v")
            idNum = idNum[1].split(".")
            idNum = int(idNum[0])
            resFO.write(
                f'{int(i + 1)}. STS {int(idNum):02d}, {n[3]:4.1f}%, "{STS_TITLE[idNum - 1]!s}"\n'
            )
            if i > 3:
                break

        resFO.write("\n")

        ResultDataByScorePercent = sorted(ResultData, key=get_score_percent_key, reverse=False)
        resFO.write(":: Top 5 STS with low result ::\n")
        for (
            i,
            n,
        ) in enumerate(ResultDataByScorePercent):
            idNum = n[0].split("v")
            idNum = idNum[1].split(".")
            idNum = int(idNum[0])
            resFO.write(
                f'{int(i + 1)}. STS {int(idNum):02d}, {n[3]:4.1f}%, "{STS_TITLE[idNum - 1]!s}"\n'
            )
            if i > 3:
                break

        resFO.write("\n")

    if debug:
        logfnFO.write(f"Test duration: {float(timeEnd - timeStart):.1f}s\n")


def main(argv):

    ShowPlatform(f"{APP_NAME!s} v{__version__!s}\n")

    sFile = None
    sEngine = None
    nHash = 32  # MB
    nThreads = 1
    nMoveTime = 1000  # 1s default
    bLog = False
    bRate = False
    sProto = "uci"  # default
    protocol = 0  # 0 uci, 1 for winboard
    stc = "1"
    nmps = 40
    nSt = 0
    bSan = False
    contempt = 0
    maxpoint = 10

    try:
        opts, _args = getopt.getopt(
            argv,
            "f:e:h:t:",
            [
                "file=",
                "engine=",
                "hash=",
                "threads=",
                "movetime=",
                "log",
                "getrating",
                "proto=",
                "tc=",
                "mps=",
                "st=",
                "san",
                "contempt=",
                "maxpoint=",
            ],
        )
    except getopt.GetoptError as err:
        print(str(err))
        usage()
        sys.exit(2)
    for opt, arg in opts:
        if opt in ("--log"):
            bLog = True
        elif opt in ("-f", "--file"):
            sFile = arg
        elif opt in ("-e", "--engine"):
            sEngine = arg
        elif opt in ("-h", "--hash"):
            nHash = int(arg)
        elif opt in ("-t", "--threads"):
            nThreads = int(arg)
        elif opt in ("--movetime"):
            nMoveTime = int(arg)
        elif opt in ("--getrating"):
            bRate = True
        elif opt in ("--proto"):
            sProto = arg
            if sProto == "wb":
                protocol = 1
        elif opt in ("--mps"):
            nmps = int(arg)
        elif opt in ("--tc"):
            stc = arg
        elif opt in ("--st"):
            nSt = arg
        elif opt in ("--san"):
            bSan = True
        elif opt in ("--contempt"):
            contempt = int(arg)
        elif opt in ("--maxpoint"):
            maxpoint = int(arg)

    # Validate engine, time, depth and file
    if sEngine is None:
        print("Engine was not defined??\n")
        usage()
        input("\nPress enter key to exit")
    elif sFile is None:
        print("EPD file was not defined??\n")
        usage()
        input("\nPress enter key to exit")
    else:
        # Verify engine exists
        if sProto == "uci" and not os.path.isfile(sEngine):
            print(f"engine {sEngine!s} is missing")
            input("Press enter key to exit")
            sys.exit(1)
        # Verify if file exists
        if not os.path.isfile(sFile):
            print(f"test file {sFile!s} is missing")
            input("Press enter key to exit")
            sys.exit(1)
        print(f"\nEngine: {sEngine!s}")
        if protocol == 0:
            print(
                f"Hash: {int(nHash)}, Threads: {int(nThreads)}, MoveTime: {float(nMoveTime) / 1000:.1f}s"
            )
        numberOfPositions = count_positions(sFile)
        print(f"Number of positions in {sFile!s}: {int(numberOfPositions)}\n")

        if sProto == "uci":
            nMoveTime = max(nMoveTime, 50)
        else:
            nMoveTime = max(nMoveTime, 1000)

        analysisTime = 50
        if bRate:
            myTime = 2.5534  # sec in intel i7-2600k
            yourTime = timeit.timeit('"-".join(str(n) for n in range(100))', number=100000)
            print(f"Your bench : {yourTime:.6f}s")
            print(f"My bench   : {myTime:.6f}s")

            if protocol == WB:
                bRate = False
            else:
                analysisTime = 200 * yourTime / myTime
                analysisTime = max(analysisTime, 50)  # ms
                print(f"Analysis Time to get CCRL 40/4 rating estimate : {analysisTime:.0f}ms")
                analysisTime = int(analysisTime)

        analyze_pos(
            sFile,
            sEngine,
            nHash,
            nThreads,
            nMoveTime,
            bLog,
            numberOfPositions,
            bRate,
            analysisTime,
            protocol,
            stc,
            nmps,
            nSt,
            bSan,
            contempt,
            maxpoint,
        )

        print("\nDone!!")
        input("Press enter key to exit")


if __name__ == "__main__":
    main(sys.argv[1:])
