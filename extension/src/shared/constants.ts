/**
 * 云端 API 地址
 */
export const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

/**
 * 默认高亮配置
 */
export const DEFAULT_HIGHLIGHT_CONFIG = {
  enabled: true,
  maxKeywords: 10,
  highlightColor: '#ffeb3b',
} as const;

/**
 * 本地存储键名
 */
export const STORAGE_KEYS = {
  DICT: 'keyword_dict',
  CONFIG: 'highlight_config',
} as const;
