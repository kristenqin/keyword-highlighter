/**
 * 调试模式（通过环境变量或开发模式检测）
 */
const DEBUG_MODE = import.meta.env.DEV || false;

/**
 * 日志前缀
 */
const LOG_PREFIX = '[Keyword Highlighter]';

/**
 * 日志工具
 */
export const logger = {
  /**
   * 调试日志（仅在调试模式下输出）
   */
  debug(message: string, ...args: any[]): void {
    if (DEBUG_MODE) {
      console.log(`${LOG_PREFIX} ${message}`, ...args);
    }
  },

  /**
   * 信息日志
   */
  info(message: string, ...args: any[]): void {
    console.info(`${LOG_PREFIX} ${message}`, ...args);
  },

  /**
   * 警告日志
   */
  warn(message: string, ...args: any[]): void {
    console.warn(`${LOG_PREFIX} ${message}`, ...args);
  },

  /**
   * 错误日志
   */
  error(message: string, error?: Error | unknown): void {
    console.error(`${LOG_PREFIX} ${message}`, error);
  },

  /**
   * 性能计时开始
   */
  timeStart(label: string): void {
    if (DEBUG_MODE) {
      console.time(`${LOG_PREFIX} ${label}`);
    }
  },

  /**
   * 性能计时结束
   */
  timeEnd(label: string): void {
    if (DEBUG_MODE) {
      console.timeEnd(`${LOG_PREFIX} ${label}`);
    }
  },
};
