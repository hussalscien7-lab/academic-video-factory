import React from "react";
import { Composition } from "remotion";
import { TollboothLesson, TimelineProps } from "./TollboothLesson";

const defaultProps: TimelineProps = {
  lesson_id: "cs_networks_tollbooth_lr_ds",
  course: "شبكات الحاسوب — المستوى الأول (CS101)",
  module_badge: "محاكاة بصرية • Kurose & Ross 8e §1.4.1",
  title: "بوابة الرسوم والطريق السريع: L/R مقابل d/s",
  textbook_ref: "Kurose & Ross 8e, §1.4.1",
  fps: 30,
  totalDuration: 40,
  durationInFrames: 1200,
  hasAudio: false,
  segments: [
    { id: "act1_metaphor", citation: "Kurose & Ross 8e §1.4.1", caption: "قافلة من 10 شاحنات تعبر بوابة رسوم ثم طريقًا سريعًا", start: 0, speech_end: 7.3, end: 8, startFrame: 0, endFrame: 240 },
    { id: "act2_transmission", citation: "Kurose & Ross 8e §1.4.1", caption: "زمن الإرسال L/R: عبور كل الشاحنات عبر البوابة", start: 8, speech_end: 15.3, end: 16, startFrame: 240, endFrame: 480 },
    { id: "act3_propagation", citation: "Kurose & Ross 8e §1.4.1", caption: "زمن الانتشار d/s: رحلة الإشارة لمسافة 2,000 كم", start: 16, speech_end: 23.3, end: 24, startFrame: 480, endFrame: 720 },
    { id: "act4_split_proof", citation: "Kurose & Ross 8e §1.4.1", caption: "البرهان البصري: 10 Mbps مقابل 100 Mbps على نفس المسافة", start: 24, speech_end: 31.3, end: 32, startFrame: 720, endFrame: 960 },
    { id: "act5_summary", citation: "Kurose & Ross 8e §1.4.1", caption: "القاعدة الذهبية: R يغيّر البوابة فقط ولا يغيّر الطريق", start: 32, speech_end: 39.3, end: 40, startFrame: 960, endFrame: 1200 },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="TollboothLesson"
      component={TollboothLesson}
      durationInFrames={1200}
      fps={30}
      width={1920}
      height={1080}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: Math.max(60, props.durationInFrames || 1200),
        fps: props.fps || 30,
      })}
    />
  );
};
