// Same three built-in themes as the HyperFrames template; a style profile can override any token with "vars".
export type Theme = {
  bg: string; bg2: string; card: string; ink: string; muted: string; acc: string; acc2: string; ok: string; bad: string;
  line: string; display: string; body: string; displayWeight: number; caps: boolean; transparent?: boolean;
};

const THEMES: Record<string, Theme> = {
  dark: { bg: "#141210", bg2: "#1C1917", card: "#211E1C", ink: "#EEEAE5", muted: "#8C857E", acc: "#D97757", acc2: "#E8A07F",
          ok: "#7BC47F", bad: "#E5534B", line: "rgba(255,255,255,.08)", display: "Georgia, 'Times New Roman', serif",
          body: "Inter, 'Helvetica Neue', Arial, sans-serif", displayWeight: 400, caps: false },
  cream: { bg: "#F4F2EE", bg2: "#F3E9C6", card: "#FFFFFF", ink: "#161514", muted: "#8E8A80", acc: "#D4A20B", acc2: "#F2D46A",
           ok: "#D4A20B", bad: "#E0484F", line: "rgba(40,30,10,.08)", display: "Montserrat, 'Arial Black', sans-serif",
           body: "Montserrat, Arial, sans-serif", displayWeight: 900, caps: true },
  white: { bg: "#FFFFFF", bg2: "#E8F4FB", card: "#FFFFFF", ink: "#1E3A44", muted: "#8A9096", acc: "#D97757", acc2: "#3B82F6",
           ok: "#22A06B", bad: "#E5534B", line: "#E5E8EC", display: "Inter, 'Helvetica Neue', Arial, sans-serif",
           body: "Inter, 'Helvetica Neue', Arial, sans-serif", displayWeight: 600, caps: false },
};

const VAR_MAP: Record<string, keyof Theme> = {
  "--bg": "bg", "--bg2": "bg2", "--card": "card", "--ink": "ink", "--muted": "muted", "--acc": "acc", "--acc2": "acc2",
  "--ok": "ok", "--bad": "bad", "--line": "line", "--display": "display", "--body": "body",
};

export const getTheme = (name?: string, vars?: Record<string, string>): Theme => {
  const t = { ...(THEMES[name ?? "white"] ?? THEMES.white) };
  for (const [k, v] of Object.entries(vars ?? {})) {
    const key = VAR_MAP[k];
    if (key) (t as Record<string, unknown>)[key] = v;
  }
  return t;
};
