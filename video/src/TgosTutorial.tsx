import React from "react";
import { Audio, Series, staticFile } from "remotion";
import { StudioFrame } from "./components/StudioFrame";
import { SCENES } from "./generated/timeline";
import { Scene01Intro } from "./scenes/Scene01Intro";
import { Scene02Overview } from "./scenes/Scene02Overview";
import { Scene03PrepEnv } from "./scenes/Scene03PrepEnv";
import { Scene04PrepMail } from "./scenes/Scene04PrepMail";
import { Scene05FrontendCfg } from "./scenes/Scene05FrontendCfg";
import { Scene06FrontendDryRun } from "./scenes/Scene06FrontendDryRun";
import { Scene07FrontendSubmit } from "./scenes/Scene07FrontendSubmit";
import { Scene08BackendEnv } from "./scenes/Scene08BackendEnv";
import { Scene09BackendSync } from "./scenes/Scene09BackendSync";
import { Scene10BackendDb } from "./scenes/Scene10BackendDb";
import { Scene11FaqOutro } from "./scenes/Scene11FaqOutro";

const SCENE_COMPONENTS: Record<string, React.FC<{ durationInFrames: number }>> = {
  scene_01: Scene01Intro,
  scene_02: Scene02Overview,
  scene_03: Scene03PrepEnv,
  scene_04: Scene04PrepMail,
  scene_05: Scene05FrontendCfg,
  scene_06: Scene06FrontendDryRun,
  scene_07: Scene07FrontendSubmit,
  scene_08: Scene08BackendEnv,
  scene_09: Scene09BackendSync,
  scene_10: Scene10BackendDb,
  scene_11: Scene11FaqOutro,
};

export const TgosTutorial: React.FC = () => {
  return (
    <Series>
      {SCENES.map((scene) => {
        const SceneComponent = SCENE_COMPONENTS[scene.id];
        return (
          <Series.Sequence key={scene.id} durationInFrames={scene.durationInFrames}>
            <Audio src={staticFile(scene.audioFile)} />
            <StudioFrame
              chapterIndex={scene.chapterIndex}
              sceneTitle={scene.sceneTitle}
              durationInFrames={scene.durationInFrames}
              cues={scene.cues}
            >
              <SceneComponent durationInFrames={scene.durationInFrames} />
            </StudioFrame>
          </Series.Sequence>
        );
      })}
    </Series>
  );
};
