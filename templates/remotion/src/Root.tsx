import React from "react";
import { CalculateMetadataFunction, Composition } from "remotion";
import { AnimatedChart, ChartProps } from "./AnimatedChart";
import { KineticTitle, KineticTitleProps } from "./KineticTitle";
import { LowerThird, LowerThirdProps } from "./LowerThird";
import { Callout, CalloutProps } from "./Callout";

// scripts/engine.py passes durationInSeconds + fps in the props of every beat.
type Timing = { durationInSeconds?: number; fps?: number };
const meta: CalculateMetadataFunction<Timing & Record<string, unknown>> = ({ props }) => {
  const fps = props.fps ?? 30;
  return { fps, durationInFrames: Math.max(1, Math.round((props.durationInSeconds ?? 5) * fps)) };
};

export const RemotionRoot: React.FC = () => (
  <>
    <Composition id="AnimatedChart" component={AnimatedChart as React.FC<ChartProps>} width={1920} height={1080} fps={30}
      durationInFrames={150} calculateMetadata={meta as never}
      defaultProps={{ kind: "bar", title: "Views per month", labels: ["Jan", "Feb", "Mar", "Apr"], values: [12, 19, 31, 52],
                      unit: "", highlight: 3, theme: "white" } as ChartProps} />
    <Composition id="KineticTitle" component={KineticTitle as React.FC<KineticTitleProps>} width={1920} height={1080} fps={30}
      durationInFrames={90} calculateMetadata={meta as never}
      defaultProps={{ kicker: "Chapter 1", title: "Set up the *project*", sub: "Five minutes, no paid tools", theme: "white" } as KineticTitleProps} />
    <Composition id="LowerThird" component={LowerThird as React.FC<LowerThirdProps>} width={1920} height={1080} fps={30}
      durationInFrames={120} calculateMetadata={meta as never}
      defaultProps={{ name: "Your Name", role: "Creator", theme: "dark" } as LowerThirdProps} />
    <Composition id="Callout" component={Callout as React.FC<CalloutProps>} width={1920} height={1080} fps={30}
      durationInFrames={90} calculateMetadata={meta as never}
      defaultProps={{ box: { x: 700, y: 380, w: 520, h: 140 }, label: "Click here", theme: "white" } as CalloutProps} />
  </>
);
