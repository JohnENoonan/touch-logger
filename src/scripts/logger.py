import os
from inspect import getframeinfo, stack
from time import gmtime, localtime, mktime, strftime, strptime

from loglevel import LogLevel

TIME_FMT = "%y-%m-%d %H:%M:%S"
DAY_FMT = "%y-%m-%d"


class LoggerExt:
    def __init__(self, ownerComp):
        self.ownerComp = ownerComp
        # clear existing errors
        self.error_dat = op("error1").par.clear.pulse()
        # configure settings
        self.Log_to_file_bool = bool(parent().par.Logtofile)
        self.Log_to_textport_bool = bool(parent().par.Logtotextport)
        self.UTC = str(parent().par.Timeformat) == "utc"
        self.Folder = parent().par.Logfolder.eval()
        self.Rotate_file = str(parent().par.Rotatefile)
        self.Logname = str(parent().par.Logname)
        # set the log level
        self.SetLevel(str(parent().par.Logginglevel))
        self.Debug("Initialized Logger")
        # delete old files if needed
        if bool(parent().par.Deleteold):
            self.delete_old_logs()

    def SetLevel(self, level):
        if level not in LogLevel.levels:
            self.Warning(f'Cannot set log level to "{level}"')
            return
        self.level = LogLevel(level)
        self.Debug("set log level to " + level)

    def Verbose(self, msg, stackindex=3):
        if self.level > LogLevel.VERBOSE():
            return
        self.log(msg, "verbose", stackindex=stackindex)

    def Debug(self, msg, stackindex=3):
        if self.level > LogLevel.DEBUG():
            return
        self.log(msg, "debug", stackindex=stackindex)

    def Info(self, msg, stackindex=3):
        if self.level > LogLevel.INFO():
            return
        self.log(msg, "info", stackindex=stackindex)

    def Warning(self, msg, stackindex=3):
        if self.level > LogLevel.WARNING():
            return
        self.log(msg, "warning", stackindex=stackindex)

    def Error(self, msg, stackindex=3):
        if self.level > LogLevel.ERROR():
            return
        self.log(msg, "error", stackindex=stackindex)

    def Fatal(self, msg, stackindex=3):
        self.log(msg, "fatal", stackindex=stackindex)

    def ComposeLog(self, msg, severity):
        """
        Create a dynamic log by being passed the everity value as a string
        """
        if severity == "info":
            self.Info(msg, stackindex=4)
        elif severity == "warning":
            self.Warning(msg, stackindex=4)
        elif severity == "error":
            self.Error(msg, stackindex=4)
        elif severity == "fatal":
            self.Fatal(msg, stackindex=4)
        else:
            self.Debug(msg, stackindex=4)

    def log(self, msg, level, stackindex=3):
        msg = self.formatMsg(msg, level, stackindex)
        self.log_to_textport(msg)
        self.log_to_file(msg)

    def log_to_file(self, msg):
        if self.Log_to_file_bool:
            if self.Rotate_file:
                if self.UTC:
                    day = gmtime()
                else:
                    day = localtime()
                root = os.path.join(self.Folder, strftime("%m", day))
                try:
                    with open(
                        os.path.join(root, strftime(DAY_FMT, day) + ".log"),
                        "a+",
                        encoding="utf-8",
                    ) as outfile:
                        outfile.write(msg + "\n")
                except FileNotFoundError:
                    os.makedirs(root)
                    return self.log_to_file(msg)

            else:
                with open(
                    os.path.join(self.Folder, self.Logname + ".log"),
                    "a+",
                    encoding="utf-8",
                ) as outfile:
                    outfile.write(msg + "\n")

    def log_to_textport(self, msg):
        if self.Log_to_textport_bool:
            print(msg)

    def delete_old_logs(self):
        self.Debug("Attempt to delete old logs")
        if self.UTC:
            day = gmtime()
        else:
            day = localtime()
        day = mktime(day)
        max_age = int(parent().par.Maxlogage) * 60 * 60 * 24
        for month in os.listdir(self.Folder):
            for log in os.listdir(os.path.join(self.Folder, month)):
                cleaned_date = log.replace(".log", "")
                old_day = mktime(strptime(cleaned_date, DAY_FMT))
                if day - old_day >= max_age:
                    self.Debug(f"Remove {log}")
                    os.remove(os.path.join(self.Folder, month, log))

    def timestamp(self):
        if self.UTC:
            return strftime(TIME_FMT, gmtime())
        return strftime(TIME_FMT, localtime())

    def formatMsg(self, msg, level, stackindex=3):
        # get the original function caller
        caller = getframeinfo(stack()[stackindex][0])
        return f"|{level.ljust(LogLevel.padding)}| {self.timestamp()} | {caller.filename}[{caller.lineno}] | {msg}"
