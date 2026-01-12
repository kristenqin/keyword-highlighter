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
 * 从 DOM 中提取纯文本内容（用于发送到云端分析）
 *
 * @returns 拼接后的文本字符串
 */
export function extractText(): string {
  const textNodes = extractTextNodes();
  return textNodes.map(node => node.text).join(' ');
}
