"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";

const SESSION_KEY = "hub-keys";
const readSessionKeys = (): { anthropicKey: string; openaiKey: string } => {
  try {
    const raw = typeof window === "undefined" ? null : sessionStorage.getItem(SESSION_KEY);
    const v = raw ? JSON.parse(raw) : {};
    return { anthropicKey: v.anthropicKey || "", openaiKey: v.openaiKey || "" };
  } catch {
    return { anthropicKey: "", openaiKey: "" };
  }
};

export type Settings = {
  anthropicKey: string;
  openaiKey: string;
  rememberKey: boolean; // false 면 키를 이 탭(sessionStorage)에만 두고, 탭을 닫으면 지운다
  model: string; // 비우면 서버 기본 모델
  editorFontSize: number;
  open: boolean;
  set: (patch: Partial<Omit<Settings, "set" | "setOpen">>) => void;
  setOpen: (open: boolean) => void;
};

export const useSettings = create<Settings>()(
  persist(
    (set, get) => ({
      ...readSessionKeys(),
      rememberKey: false,
      model: "",
      editorFontSize: 13,
      open: false,
      set: (patch) => {
        set(patch);
        if (patch.anthropicKey !== undefined || patch.openaiKey !== undefined)
          try {
            const { anthropicKey, openaiKey } = get();
            if (anthropicKey || openaiKey) sessionStorage.setItem(SESSION_KEY, JSON.stringify({ anthropicKey, openaiKey }));
            else sessionStorage.removeItem(SESSION_KEY);
          } catch {}
      },
      setOpen: (open) => set({ open }),
    }),
    {
      name: "hub-settings",
      // 키는 "계속 기억"을 켠 경우에만 localStorage 에 남긴다 (XSS 시 노출 범위 축소)
      partialize: ({ anthropicKey, openaiKey, rememberKey, model, editorFontSize }) => ({
        ...(rememberKey ? { anthropicKey, openaiKey } : {}),
        rememberKey,
        model,
        editorFontSize,
      }),
    },
  ),
);

export const hasKey = (s: Pick<Settings, "anthropicKey" | "openaiKey">) => !!(s.anthropicKey || s.openaiKey);

/** 학습 진도 (완료한 강의, 퀴즈 점수, 마지막으로 본 강의) */
type Progress = {
  done: Record<string, number>; // lessonId → 완료 시각
  quiz: Record<string, number>; // lessonId → 맞힌 개수
  answers: Record<string, (number | null)[]>; // lessonId → 문항별로 고른 보기 (안 풀었으면 null)
  last: Record<string, string>; // course → 마지막으로 본 lessonId
  toggle: (id: string) => void;
  markDone: (id: string) => void;
  setQuiz: (id: string, score: number) => void;
  setAnswers: (id: string, picked: (number | null)[] | null) => void;
  visit: (course: string, id: string) => void;
};

export const useProgress = create<Progress>()(
  persist(
    (set) => ({
      done: {},
      quiz: {},
      answers: {},
      last: {},
      toggle: (id) =>
        set((s) => {
          const done = { ...s.done };
          if (done[id]) delete done[id];
          else done[id] = Date.now();
          return { done };
        }),
      markDone: (id) => set((s) => (s.done[id] ? s : { done: { ...s.done, [id]: Date.now() } })),
      setQuiz: (id, score) => set((s) => ({ quiz: { ...s.quiz, [id]: score } })),
      setAnswers: (id, picked) =>
        set((s) => {
          const answers = { ...s.answers };
          if (picked) answers[id] = picked;
          else delete answers[id];
          return { answers };
        }),
      visit: (course, id) => set((s) => (s.last[course] === id ? s : { last: { ...s.last, [course]: id } })),
    }),
    { name: "hub-progress" },
  ),
);
