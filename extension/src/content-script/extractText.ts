/**
 * 文本节点信息
 */
export interface TextNodeInfo {
  node: Node;        // 原始文本节点
  text: string;      // 文本内容
  parent: Element;   // 父元素
}

/**
 * 不应该被高亮的标签名称
 */
const EXCLUDED_TAGS = new Set([
  'SCRIPT', 'STYLE', 'NOSCRIPT',
  'CODE', 'PRE',
  'TEXTAREA', 'INPUT', 'SELECT',
  'SVG', 'CANVAS',
  'IFRAME',
]);

/**
 * 检查元素是否应该被排除
 */
function shouldExcludeElement(element: Element): boolean {
  // 检查标签名
  if (EXCLUDED_TAGS.has(element.tagName)) {
    return true;
  }

  // 检查是否已经被高亮
  if (element.classList?.contains('keyword-highlight')) {
    return true;
  }

  // 检查是否隐藏
  if (element instanceof HTMLElement) {
    const style = window.getComputedStyle(element);
    if (style.display === 'none' || style.visibility === 'hidden') {
      return true;
    }
  }

  return false;
}

/**
 * 检查节点的所有祖先元素是否应该被排除
 */
function hasExcludedAncestor(node: Node): boolean {
  let current = node.parentElement;
  while (current) {
    if (shouldExcludeElement(current)) {
      return true;
    }
    current = current.parentElement;
  }
  return false;
}

/**
 * 从 DOM 中提取所有可以高亮的文本节点
 *
 * @returns 文本节点信息数组
 */
export function extractTextNodes(): TextNodeInfo[] {
  console.log('[提取文本] 开始提取文本节点');
  const textNodes: TextNodeInfo[] = [];

  // 创建 TreeWalker 来遍历所有文本节点
  const walker = document.createTreeWalker(
    document.body,
    NodeFilter.SHOW_TEXT,
    {
      acceptNode(node: Node): number {
        // 过滤空白文本节点
        const text = node.textContent?.trim() || '';
        if (text.length === 0) {
          return NodeFilter.FILTER_REJECT;
        }

        // 检查父元素是否应该被排除
        if (hasExcludedAncestor(node)) {
          return NodeFilter.FILTER_REJECT;
        }

        return NodeFilter.FILTER_ACCEPT;
      }
    }
  );

  // 收集所有符合条件的文本节点
  let currentNode: Node | null = walker.nextNode();
  while (currentNode) {
    const parent = currentNode.parentElement;
    if (parent) {
      textNodes.push({
        node: currentNode,
        text: currentNode.textContent || '',
        parent: parent,
      });
    }
    currentNode = walker.nextNode();
  }

  console.log(`[提取文本] 找到 ${textNodes.length} 个文本节点`);
  if (textNodes.length > 0) {
    console.log('[提取文本] 前几个节点示例:', textNodes.slice(0, 3).map(n => ({
      文本: n.text.substring(0, 50),
      父标签: n.parent.tagName
    })));
  }

  return textNodes;
}

/**
 * 从指定节点列表中提取文本节点（用于增量高亮）
 */
export function extractTextNodesFromNodes(nodes: Node[]): TextNodeInfo[] {
  const textNodes: TextNodeInfo[] = [];

  for (const root of nodes) {
    const walker = document.createTreeWalker(
      root,
      NodeFilter.SHOW_TEXT,
      {
        acceptNode(node: Node): number {
          const text = node.textContent?.trim() || '';
          if (text.length === 0) return NodeFilter.FILTER_REJECT;
          if (hasExcludedAncestor(node)) return NodeFilter.FILTER_REJECT;
          return NodeFilter.FILTER_ACCEPT;
        }
      }
    );

    // root 本身可能就是文本节点
    if (root.nodeType === Node.TEXT_NODE) {
      const text = root.textContent?.trim() || '';
      const parent = root.parentElement;
      if (text.length > 0 && parent && !hasExcludedAncestor(root)) {
        textNodes.push({ node: root, text: root.textContent || '', parent });
      }
    }

    let current = walker.nextNode();
    while (current) {
      const parent = current.parentElement;
      if (parent) {
        textNodes.push({ node: current, text: current.textContent || '', parent });
      }
      current = walker.nextNode();
    }
  }

  return textNodes;
}

/**
 * 从 DOM 中提取纯文本内容（用于发送到云端分析）
 *
 * @returns 拼接后的文本字符串
 */
function joinForAnalysis(parts: string[]): string {
  let out = '';
  for (const part of parts) {
    if (!part) continue;
    if (!out) {
      out = part;
      continue;
    }

    const prev = out[out.length - 1];
    const next = part[0];
    const hasWhitespaceBoundary = /\s/.test(prev) || /\s/.test(next);
    const alphaNumBoundary = /[A-Za-z0-9]/.test(prev) && /[A-Za-z0-9]/.test(next);
    const cjkBoundary = /[\u4e00-\u9fff]/.test(prev) && /[\u4e00-\u9fff]/.test(next);

    if (hasWhitespaceBoundary || alphaNumBoundary || cjkBoundary) {
      out += part;
    } else {
      out += ` ${part}`;
    }
  }
  return out;
}

export function extractText(): string {
  const textNodes = extractTextNodes();
  return joinForAnalysis(textNodes.map(node => node.text));
}

const BLOCK_TAGS = new Set([
  'P', 'LI', 'H1', 'H2', 'H3', 'H4', 'H5', 'H6',
  'BLOCKQUOTE', 'TD', 'TH', 'FIGCAPTION', 'SECTION', 'ARTICLE', 'DIV',
]);

export interface ParagraphInfo {
  id: string;
  element: Element;
  text: string;
  textNodes: TextNodeInfo[];
}

/**
 * 按块级元素切分段落，每个段落包含其文本节点列表。
 * 只保留"叶子"块级元素（祖先中没有其他块级元素），避免同一文本节点被多个段落共享。
 */
export function extractParagraphs(): ParagraphInfo[] {
  const paragraphs: ParagraphInfo[] = [];
  let idx = 0;

  // Collect all candidate block elements
  const candidates: Element[] = [];
  const walker = document.createTreeWalker(
    document.body,
    NodeFilter.SHOW_ELEMENT,
    {
      acceptNode(node: Node): number {
        const el = node as Element;
        if (shouldExcludeElement(el)) return NodeFilter.FILTER_REJECT;
        if (BLOCK_TAGS.has(el.tagName)) return NodeFilter.FILTER_ACCEPT;
        return NodeFilter.FILTER_SKIP;
      }
    }
  );

  let el = walker.nextNode() as Element | null;
  while (el) {
    candidates.push(el);
    el = walker.nextNode() as Element | null;
  }

  // Keep only leaf candidates: those whose ancestor is not also a candidate
  const candidateSet = new Set(candidates);
  const leaves = candidates.filter(el => {
    let parent = el.parentElement;
    while (parent && parent !== document.body) {
      if (candidateSet.has(parent)) return false;
      parent = parent.parentElement;
    }
    return true;
  });

  for (const leaf of leaves) {
    const textNodes = extractTextNodesFromNodes([leaf]);
    const text = joinForAnalysis(textNodes.map(n => n.text)).trim();
    if (text.length >= 10) {
      const id = `p-${idx++}`;
      leaf.setAttribute('data-paragraph-id', id);
      paragraphs.push({ id, element: leaf, text, textNodes });
    }
  }

  return paragraphs;
}
