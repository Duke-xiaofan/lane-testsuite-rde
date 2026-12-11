# coding=utf-8
"""日志配置模块。

- 控制台输出：彩色日志（stderr）
- 文件输出：按天切分，统一保存在项目根目录的 ``logs`` 目录下
"""
import os
import sys

import logbook
from logbook import Logger, TimedRotatingFileHandler
from logbook.more import ColorizedStderrHandler

# 项目根目录（lane-testsuite）
BasePath = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
if BasePath not in sys.path:
    sys.path.append(BasePath)

# 日志存放路径：<项目根目录>/logs
# 实际文件名由 logbook 按天生成，例如 logs/log-2026-10-19.log
LOG_DIR = os.path.join(BasePath, "logs")
LOG_FILE = os.path.join(LOG_DIR, "log.log")
os.makedirs(LOG_DIR, exist_ok=True)


def log_type(record, handler):
    """日志格式化函数，输出格式与原有实现保持一致。"""
    return "[{date}] [{level}] [{filename}] [{func_name}] [{lineno}] {msg}".format(
        date=record.time,  # 日志时间
        level=record.level_name,  # 日志等级
        filename=os.path.basename(record.filename),  # 文件名
        func_name=record.func_name,  # 函数名
        lineno=record.lineno,  # 行号
        msg=record.message,  # 日志内容
    )


# 日志打印到屏幕（彩色）
log_std = ColorizedStderrHandler(bubble=True)
log_std.formatter = log_type

# 日志打印到文件（按天切割，utf-8 编码）
log_file = TimedRotatingFileHandler(
    LOG_FILE,
    date_format="%Y-%m-%d",
    bubble=True,
    encoding="utf-8",
)
log_file.formatter = log_type

# 脚本日志
run_log = Logger("global_log")


def init_logger(level=logbook.DEBUG):
    """初始化日志，可重复调用而不会重复挂载 handler。

    :param level: 日志级别，默认 debug。
    :return: 配置好的 Logger 实例。
    """
    logbook.set_datetime_format("local")
    run_log.handlers = [log_file, log_std]
    run_log.level = level
    return run_log


# 日志等级：
# critical  严重错误，会导致程序退出
# error     可控范围内的错误
# warning   警告信息
# notice    大多情况下希望看到的记录
# info      大多情况不希望看到的记录
# debug     调试程序时详细输出的记录

# 导入模块时完成初始化
logger = init_logger()

if __name__ == "__main__":
    run_log.debug("")
