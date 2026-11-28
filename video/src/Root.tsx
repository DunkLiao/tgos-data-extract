import React from "react";
import { Composition, Still } from "remotion";
import { FPS, TOTAL_DURATION_FRAMES } from "./generated/timeline";
import { TgosTutorial } from "./TgosTutorial";
import { YoutubeThumbnail } from "./scenes/YoutubeThumbnail";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      <Composition
        id="TgosTutorial"
        component={TgosTutorial}
        durationInFrames={TOTAL_DURATION_FRAMES}
        fps={FPS}
        width={1920}
        height={1080}
      />
      <Still
        id="YoutubeThumbnail"
        component={YoutubeThumbnail}
        width={1280}
        height={720}
      />
    </>
  );
};
