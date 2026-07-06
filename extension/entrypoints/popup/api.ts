// Тонкий клиент к бэкенду AI Brief Decoder.
import type { RunResponse } from "./types";

const API_BASE = "http://localhost:8000";

export class ApiError extends Error {}

export async function decodeBrief(text: string): Promise<RunResponse> {
  let resp: Response;
  try {
    resp = await fetch(`${API_BASE}/v1/briefs/decode`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text }),
    });
  } catch {
    throw new ApiError(
      "Не удалось связаться с бэкендом. Запущен ли сервер на localhost:8000?",
    );
  }

  if (!resp.ok) {
    // Ошибки валидации запроса (422) и прочие сетевые статусы.
    if (resp.status === 422) {
      throw new ApiError("Текст брифа не прошёл проверку (пустой или слишком длинный).");
    }
    throw new ApiError(`Бэкенд вернул ошибку: HTTP ${resp.status}`);
  }

  return (await resp.json()) as RunResponse;
}
