import type { AnalyzeRequest, AnalyzeResponse } from '../shared/types';
import { API_URL } from '../shared/constants';

/**
 * 调用云端 API 分析文本
 */
export async function analyzeText(text: string): Promise<string[]> {
  try {
    const request: AnalyzeRequest = { text };
    const response = await fetch(`${API_URL}/analyze`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(request),
    });

    if (!response.ok) {
      throw new Error(`API error: ${response.status}`);
    }

    const data: AnalyzeResponse = await response.json();
    return data.keywords;
  } catch (error) {
    console.error('Failed to analyze text:', error);
    return [];
  }
}
