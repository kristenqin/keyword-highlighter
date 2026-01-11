import type { HighlightConfig } from '../shared/types';
import { STORAGE_KEYS, DEFAULT_HIGHLIGHT_CONFIG } from '../shared/constants';

/**
 * 获取高亮配置
 */
export async function getConfig(): Promise<HighlightConfig> {
  try {
    const result = await chrome.storage.local.get(STORAGE_KEYS.CONFIG);
    return result[STORAGE_KEYS.CONFIG] || DEFAULT_HIGHLIGHT_CONFIG;
  } catch (error) {
    console.error('[Keyword Highlighter] Failed to get config:', error);
    return DEFAULT_HIGHLIGHT_CONFIG;
  }
}

/**
 * 保存高亮配置
 */
export async function saveConfig(config: HighlightConfig): Promise<void> {
  try {
    await chrome.storage.local.set({ [STORAGE_KEYS.CONFIG]: config });
  } catch (error) {
    console.error('[Keyword Highlighter] Failed to save config:', error);
  }
}

/**
 * 更新部分配置
 */
export async function updateConfig(
  partial: Partial<HighlightConfig>
): Promise<void> {
  const config = await getConfig();
  const updated = { ...config, ...partial };
  await saveConfig(updated);
}
