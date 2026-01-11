import type { DictEntry } from '../shared/types';
import { STORAGE_KEYS } from '../shared/constants';

/**
 * 获取本地词典
 */
export async function getDict(): Promise<DictEntry[]> {
  try {
    const result = await chrome.storage.local.get(STORAGE_KEYS.DICT);
    return result[STORAGE_KEYS.DICT] || [];
  } catch (error) {
    console.error('Failed to get dict:', error);
    return [];
  }
}

/**
 * 保存本地词典
 */
export async function saveDict(dict: DictEntry[]): Promise<void> {
  try {
    await chrome.storage.local.set({ [STORAGE_KEYS.DICT]: dict });
  } catch (error) {
    console.error('Failed to save dict:', error);
  }
}

/**
 * 添加词条
 */
export async function addWord(word: string, weight: number = 1): Promise<void> {
  const dict = await getDict();
  const entry: DictEntry = {
    word,
    weight,
    addedAt: Date.now(),
  };
  dict.push(entry);
  await saveDict(dict);
}

/**
 * 删除词条
 */
export async function removeWord(word: string): Promise<void> {
  const dict = await getDict();
  const filtered = dict.filter(entry => entry.word !== word);
  await saveDict(filtered);
}
