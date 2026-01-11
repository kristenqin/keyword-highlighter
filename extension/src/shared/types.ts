/**
 * 关键词类型
 */
export interface Keyword {
  text: string;
  score?: number;
}

/**
 * 高亮配置
 */
export interface HighlightConfig {
  enabled: boolean;
  maxKeywords: number;
  highlightColor: string;
}

/**
 * 本地词典项
 */
export interface DictEntry {
  word: string;
  weight: number;
  addedAt: number;
}

/**
 * 云端请求
 */
export interface AnalyzeRequest {
  text: string;
}

/**
 * 云端响应
 */
export interface AnalyzeResponse {
  keywords: string[];
}
