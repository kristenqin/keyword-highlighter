import type { TextNodeInfo } from './extractText';
import type { HighlightConfig } from '../shared/types';

/**
 * 高亮标记的类名
 */
const HIGHLIGHT_CLASS = 'keyword-highlight';

/**
 * 已注入样式的标记
 */
let styleInjected = false;

/**
 * 注入高亮样式到页面
 */
function injectStyles(config: HighlightConfig): void {
  if (styleInjected) {
    // 只更新 CSS 变量
    document.documentElement.style.setProperty('--highlight-color', config.highlightColor);
    return;
  }

  const style = document.createElement('style');
  style.id = 'keyword-highlighter-styles';
  style.textContent = `
    mark.${HIGHLIGHT_CLASS} {
      background-color: var(--highlight-color, ${config.highlightColor});
      color: inherit;
      padding: 0 2px;
      border-radius: 2px;
      transition: background-color 0.2s ease;
      cursor: default;
    }

    mark.${HIGHLIGHT_CLASS}:hover {
      filter: brightness(0.9);
    }
  `;

  document.head.appendChild(style);
  document.documentElement.style.setProperty('--highlight-color', config.highlightColor);
  styleInjected = true;
}

/**
 * 转义正则表达式特殊字符
 */
function escapeRegExp(text: string): string {
  return text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
}

/**
 * 创建关键词匹配正则表达式
 * 支持中文分词边界
 */
function createKeywordRegex(keyword: string): RegExp {
  const escaped = escapeRegExp(keyword);
  // 中文字符边界：前后可以是非中文字符、标点符号或字符串开头/结尾
  // 使用 Unicode 范围：\u4e00-\u9fa5 表示中文字符
  return new RegExp(
    `(?<![\\u4e00-\\u9fa5])${escaped}(?![\\u4e00-\\u9fa5])`,
    'g'
  );
}

/**
 * 在单个文本节点中高亮关键词
 */
function highlightInTextNode(
  textNode: TextNodeInfo,
  keywords: string[],
): void {
  const { node, text, parent } = textNode;

  // 查找所有匹配位置
  interface Match {
    keyword: string;
    index: number;
    length: number;
  }

  const matches: Match[] = [];

  for (const keyword of keywords) {
    const regex = createKeywordRegex(keyword);
    let match: RegExpExecArray | null;

    while ((match = regex.exec(text)) !== null) {
      matches.push({
        keyword,
        index: match.index,
        length: keyword.length,
      });
    }
  }

  // 如果没有匹配，直接返回
  if (matches.length === 0) {
    return;
  }

  // 按位置排序并去重（避免重叠）
  matches.sort((a, b) => a.index - b.index);

  const filteredMatches: Match[] = [];
  let lastEnd = -1;

  for (const match of matches) {
    if (match.index >= lastEnd) {
      filteredMatches.push(match);
      lastEnd = match.index + match.length;
    }
  }

  // 从后往前替换（避免索引变化）
  const fragment = document.createDocumentFragment();
  let lastIndex = 0;

  for (const match of filteredMatches) {
    // 添加匹配之前的文本
    if (match.index > lastIndex) {
      fragment.appendChild(
        document.createTextNode(text.substring(lastIndex, match.index))
      );
    }

    // 创建高亮标记
    const mark = document.createElement('mark');
    mark.className = HIGHLIGHT_CLASS;
    mark.textContent = text.substring(match.index, match.index + match.length);
    fragment.appendChild(mark);

    lastIndex = match.index + match.length;
  }

  // 添加剩余文本
  if (lastIndex < text.length) {
    fragment.appendChild(document.createTextNode(text.substring(lastIndex)));
  }

  // 替换原始文本节点
  parent.replaceChild(fragment, node);
}

/**
 * 渲染关键词高亮
 *
 * @param textNodes 文本节点数组
 * @param keywords 关键词列表
 * @param config 高亮配置
 */
export function renderHighlights(
  textNodes: TextNodeInfo[],
  keywords: string[],
  config: HighlightConfig
): void {
  if (keywords.length === 0 || textNodes.length === 0) {
    return;
  }

  // 注入样式
  injectStyles(config);

  // 限制关键词数量
  const limitedKeywords = keywords.slice(0, config.maxKeywords);

  // 对每个文本节点进行高亮
  for (const textNode of textNodes) {
    try {
      highlightInTextNode(textNode, limitedKeywords);
    } catch (error) {
      console.error('[Keyword Highlighter] Failed to highlight node:', error);
    }
  }
}

/**
 * 清除所有高亮
 */
export function clearHighlights(): void {
  const marks = document.querySelectorAll(`mark.${HIGHLIGHT_CLASS}`);

  marks.forEach(mark => {
    const parent = mark.parentNode;
    if (parent) {
      // 将 mark 标签替换为纯文本
      const textNode = document.createTextNode(mark.textContent || '');
      parent.replaceChild(textNode, mark);

      // 合并相邻的文本节点
      parent.normalize();
    }
  });
}
