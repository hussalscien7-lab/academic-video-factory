import React from "react";
import {
  AbsoluteFill,
  Audio,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";

export interface SegmentItem {
  id: string;
  citation: string;
  caption: string;
  start: number;
  speech_end: number;
  end: number;
  startFrame: number;
  endFrame: number;
}

export interface TimelineProps {
  lesson_id: string;
  course: string;
  module_badge: string;
  title: string;
  textbook_ref: string;
  fps: number;
  totalDuration: number;
  durationInFrames: number;
  hasAudio: boolean;
  segments: SegmentItem[];
}

const FONT_URL =
  "https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800;900&family=JetBrains+Mono:wght@600;700;800&display=swap";

const Truck: React.FC<{ x: number; y: number; color: string; index: number; scale?: number }> = ({
  x,
  y,
  color,
  index,
  scale = 1,
}) => (
  <g transform={`translate(${x}, ${y}) scale(${scale})`}>
    <rect x={-34} y={-20} width={52} height={34} rx={7} fill={color} stroke="#E2E8F0" strokeWidth={2} />
    <rect x={-52} y={-11} width={18} height={25} rx={5} fill="#0F172A" stroke={color} strokeWidth={2} />
    <circle cx={-40} cy={17} r={6} fill="#CBD5E1" />
    <circle cx={2} cy={17} r={6} fill="#CBD5E1" />
    <text x={-8} y={4} textAnchor="middle" fill="#0F172A" fontSize={14} fontWeight={900} fontFamily="JetBrains Mono, monospace">
      {index}
    </text>
  </g>
);

export const TollboothLesson: React.FC<TimelineProps> = (props) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const segs = props.segments;
  const getSeg = (id: string, fallbackIdx: number) =>
    segs.find((s) => s.id === id) || segs[Math.min(fallbackIdx, segs.length - 1)];

  const s1 = getSeg("act1_metaphor", 0);
  const s2 = getSeg("act2_transmission", 1);
  const s3 = getSeg("act3_propagation", 2);
  const s4 = getSeg("act4_split_proof", 3);
  const s5 = getSeg("act5_summary", 4);

  const activeSeg =
    segs.find((s) => frame >= s.startFrame && frame < s.endFrame) || segs[segs.length - 1];

  const progressPct = interpolate(frame, [0, durationInFrames], [0, 100], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Act progress helpers (0..1)
  const actP = (seg: SegmentItem) =>
    interpolate(frame, [seg.startFrame, Math.max(seg.startFrame + 1, seg.endFrame)], [0, 1], {
      extrapolateLeft: "clamp",
      extrapolateRight: "clamp",
    });

  const isAct1 = frame < s2.startFrame;
  const isAct2 = frame >= s2.startFrame && frame < s3.startFrame;
  const isAct3 = frame >= s3.startFrame && frame < s4.startFrame;
  const isAct4 = frame >= s4.startFrame && frame < s5.startFrame;
  const isAct5 = frame >= s5.startFrame;

  // Smooth spring entrances
  const headerEntrance = spring({ frame, fps, config: { damping: 18 } });

  return (
    <AbsoluteFill
      style={{
        direction: "rtl",
        background: "radial-gradient(circle at 20% 10%, #172554 0%, #090F1E 58%, #04070F 100%)",
        color: "#F8FAFC",
        fontFamily: "'Cairo', 'Noto Sans Arabic', sans-serif",
        padding: "34px 58px 28px 58px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      <style>{`@import url('${FONT_URL}');`}</style>
      {props.hasAudio ? <Audio src={staticFile("narration.mp3")} /> : null}

      {/* Top Header — Pure RTL Flexbox (Zero Clipping!) */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          borderBottom: "1.5px solid rgba(148,163,184,0.22)",
          paddingBottom: 14,
          opacity: headerEntrance,
        }}
      >
        <div style={{ fontSize: 25, fontWeight: 900, color: "#38BDF8" }}>{props.course}</div>
        <div
          style={{
            background: "rgba(56,189,248,0.14)",
            border: "1.5px solid rgba(56,189,248,0.5)",
            color: "#7DD3FC",
            fontSize: 20,
            fontWeight: 800,
            padding: "7px 22px",
            borderRadius: 999,
          }}
        >
          {props.module_badge}
        </div>
      </div>

      {/* Main Visual Stage */}
      <div
        style={{
          flex: 1,
          margin: "16px 0",
          background: "rgba(15, 23, 42, 0.80)",
          border: "2px solid rgba(56, 189, 248, 0.24)",
          borderRadius: 28,
          position: "relative",
          overflow: "hidden",
          display: "flex",
          flexDirection: "column",
          padding: "26px 36px",
        }}
      >
        {/* ACT 1 & ACT 2: Tollbooth Gate & Caravan (L/R) */}
        {(isAct1 || isAct2) && (() => {
          const p = isAct1 ? actP(s1) : actP(s2);
          const gateWidth = isAct2
            ? interpolate(p, [0, 0.55, 0.72, 1], [68, 68, 124, 124], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })
            : 68;
          const gateColor = isAct2 && p > 0.6 ? "#22C55E" : "#A855F7";
          const passedCount = isAct2 ? Math.min(10, Math.floor(p * 11)) : 0;
          const elapsedSec = isAct2 ? (p * (p > 0.6 ? 5.0 : 10.0)).toFixed(1) : "0.0";

          return (
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              {/* RTL Title Bar */}
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div style={{ fontSize: 34, fontWeight: 900, color: "#F8FAFC" }}>
                  {isAct1
                    ? "الاستعارة الفيزيائية: قافلة حزمة (L) ← بوابة إرسال (R) ← طريق سريع (d)"
                    : "1) زمن الإرسال (d_trans = L / R): خروج كل الشاحنات من البوابة"}
                </div>
                <div
                  style={{
                    background: "rgba(168,85,247,0.18)",
                    border: `2px solid ${gateColor}`,
                    borderRadius: 16,
                    padding: "8px 22px",
                    fontFamily: "JetBrains Mono, monospace",
                    direction: "ltr",
                    fontSize: 26,
                    fontWeight: 800,
                    color: "#E9D5FF",
                  }}
                >
                  {isAct2 ? `d_trans = L / R  |  ${passedCount}/10  (${elapsedSec} s)` : "L = 10 Trucks | d = 2,000 km"}
                </div>
              </div>

              {/* Live SVG Highway & Tollbooth Simulation */}
              <svg viewBox="0 0 1720 460" style={{ width: "100%", height: "100%" }}>
                {/* Road surface */}
                <rect x={40} y={180} width={1640} height={116} rx={18} fill="#1E293B" stroke="#334155" strokeWidth={3} />
                <line x1={70} y1={238} x2={1650} y2={238} stroke="#475569" strokeWidth={5} strokeDasharray="24 18" />

                {/* Highway distance sign on left */}
                <g transform="translate(210, 110)">
                  <rect x={-130} y={-32} width={260} height={64} rx={14} fill="#0F172A" stroke="#22C55E" strokeWidth={2.5} />
                  <text x={0} y={8} textAnchor="middle" fill="#86EFAC" fontSize={22} fontWeight={800}>
                    طريق سريع: 2,000 km
                  </text>
                </g>

                {/* Tollbooth Gate at x=980 */}
                <g transform="translate(980, 238)">
                  <rect x={-26} y={-110} width={52} height={220} rx={12} fill="rgba(168,85,247,0.22)" stroke={gateColor} strokeWidth={4} />
                  <rect x={-14} y={-gateWidth / 2} width={28} height={gateWidth} rx={6} fill="#090F1E" stroke={gateColor} strokeWidth={3} />
                  <text x={0} y={-126} textAnchor="middle" fill={gateColor} fontSize={24} fontWeight={900}>
                    {isAct2 && p > 0.6 ? "بوابة أوسع (2R) ← أسرع!" : "بوابة الإرسال (R)"}
                  </text>
                </g>

                {/* 10 Animated Packet Trucks moving Right -> Left through Tollbooth */}
                {Array.from({ length: 10 }).map((_, idx) => {
                  const baseStart = 1120 + idx * 62;
                  const moveDist = isAct1 ? p * 120 : p * 1180;
                  const x = Math.max(95 + (9 - idx) * 62, baseStart - moveDist);
                  const passed = x < 960;
                  return (
                    <Truck
                      key={idx}
                      x={x}
                      y={238}
                      index={idx + 1}
                      color={passed ? "#38BDF8" : "#F59E0B"}
                    />
                  );
                })}
              </svg>

              {/* Visual Takeaway Footer */}
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 22, fontWeight: 800, color: "#CBD5E1" }}>
                <span>🟠 قبل البوابة: بتّات تنتظر الدخول إلى السلك</span>
                <span>🔵 بعد البوابة: بتّات دخلت السلك بالفعل</span>
                <span style={{ color: "#4ADE80" }}>توسيع البوابة (R) ⇐ تقليص L/R فورًا</span>
              </div>
            </div>
          );
        })()}

        {/* ACT 3: Propagation Delay (d/s) Across 2,000 km Fiber */}
        {isAct3 && (() => {
          const p = actP(s3);
          const pulseX = interpolate(p, [0, 0.85], [1560, 160], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          const kmDone = Math.round(interpolate(p, [0, 0.85], [0, 2000], { extrapolateLeft: "clamp", extrapolateRight: "clamp" }));
          const msDone = (kmDone / 200).toFixed(1);

          return (
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div style={{ fontSize: 34, fontWeight: 900, color: "#4ADE80" }}>
                  2) زمن الانتشار (d_prop = d / s): رحلة الضوء في الألياف البصرية
                </div>
                <div
                  style={{
                    background: "rgba(34,197,94,0.16)",
                    border: "2px solid #22C55E",
                    borderRadius: 16,
                    padding: "8px 22px",
                    fontFamily: "JetBrains Mono, monospace",
                    direction: "ltr",
                    fontSize: 26,
                    fontWeight: 800,
                    color: "#BBF7D0",
                  }}
                >
                  {kmDone} km / 2,000 km  |  {msDone} ms
                </div>
              </div>

              <svg viewBox="0 0 1720 460" style={{ width: "100%", height: "100%" }}>
                {/* Fiber Highway */}
                <line x1={160} y1={240} x2={1560} y2={240} stroke="#1E293B" strokeWidth={28} strokeLinecap="round" />
                <line x1={pulseX} y1={240} x2={1560} y2={240} stroke="#22C55E" strokeWidth={12} strokeLinecap="round" />

                {/* Distance Milestones */}
                {[0, 500, 1000, 1500, 2000].map((km) => {
                  const mx = interpolate(km, [0, 2000], [1560, 160]);
                  const lit = kmDone >= km;
                  return (
                    <g key={km} transform={`translate(${mx}, 240)`}>
                      <circle r={11} fill={lit ? "#22C55E" : "#475569"} />
                      <text x={0} y={56} textAnchor="middle" fill={lit ? "#86EFAC" : "#64748B"} fontSize={22} fontWeight={800} fontFamily="JetBrains Mono, monospace">
                        {km} km
                      </text>
                    </g>
                  );
                })}

                {/* Cities */}
                <g transform="translate(1560, 150)">
                  <rect x={-90} y={-28} width={180} height={56} rx={14} fill="#0F172A" stroke="#38BDF8" strokeWidth={2.5} />
                  <text x={0} y={8} textAnchor="middle" fill="#E0F2FE" fontSize={22} fontWeight={900}>المُرسِل (0 km)</text>
                </g>
                <g transform="translate(160, 150)">
                  <rect x={-105} y={-28} width={210} height={56} rx={14} fill="#0F172A" stroke="#22C55E" strokeWidth={2.5} />
                  <text x={0} y={8} textAnchor="middle" fill="#BBF7D0" fontSize={22} fontWeight={900}>المُستقبِل (2,000 km)</text>
                </g>

                {/* Leading Photon / First Truck */}
                <Truck x={pulseX} y={240} color="#22C55E" index={1} scale={1.2} />
              </svg>

              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 23, fontWeight: 800, color: "#BBF7D0" }}>
                <span>سرعة الإشارة في الألياف: s ≈ 2 × 10⁸ m/s</span>
                <span style={{ fontFamily: "JetBrains Mono, monospace", direction: "ltr" }}>d_prop = 2,000,000 m / 2×10⁸ m/s = 10.0 ms</span>
              </div>
            </div>
          );
        })()}

        {/* ACT 4: Split-Screen Proof (10 Mbps vs 100 Mbps Race!) */}
        {isAct4 && (() => {
          const p = actP(s4);
          // Leading bit travels at EXACT SAME speed on both highways!
          const leadX = interpolate(p, [0, 0.88], [1480, 180], { extrapolateLeft: "clamp", extrapolateRight: "clamp" });
          const ms = (interpolate(p, [0, 0.88], [0, 10], { extrapolateLeft: "clamp", extrapolateRight: "clamp" })).toFixed(1);

          return (
            <div style={{ flex: 1, display: "flex", flexDirection: "column", justifyContent: "space-between", gap: 18 }}>
              <div style={{ fontSize: 33, fontWeight: 900, color: "#FBBF24", textAlign: "center" }}>
                البرهان الحاسم: سباق رابط 10 Mbps مقابل رابط 100 Mbps على نفس المسافة (2,000 km)
              </div>

              {/* Lane 1: 10 Mbps (Narrow Gate, Long Caravan) */}
              <div style={{ flex: 1, background: "#0B1224", border: "2px solid #F59E0B", borderRadius: 20, padding: "14px 24px", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontSize: 24, fontWeight: 900, color: "#FBBF24" }}>رابط 10 Mbps (بوابة ضيقة ← قافلة ممدودة زمنيًا)</span>
                  <span style={{ fontFamily: "JetBrains Mono, monospace", direction: "ltr", fontSize: 22, fontWeight: 800, color: "#FDE68A" }}>
                    d_prop = {ms} ms (وصول أول بت)
                  </span>
                </div>
                <svg viewBox="0 0 1660 120" style={{ width: "100%", height: 110 }}>
                  <line x1={160} y1={60} x2={1500} y2={60} stroke="#334155" strokeWidth={14} strokeLinecap="round" />
                  {[0, 1, 2, 3, 4].map((i) => (
                    <Truck key={i} x={Math.min(1520, leadX + i * 95)} y={60} color="#F59E0B" index={i + 1} scale={0.85} />
                  ))}
                </svg>
              </div>

              {/* Lane 2: 100 Mbps (10x Wider Gate, Compact Caravan — SAME arrival of leading bit!) */}
              <div style={{ flex: 1, background: "#0B1224", border: "2px solid #22C55E", borderRadius: 20, padding: "14px 24px", display: "flex", flexDirection: "column", justifyContent: "space-between" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <span style={{ fontSize: 24, fontWeight: 900, color: "#4ADE80" }}>رابط 100 Mbps (بوابة أوسع 10× ← قافلة مضغوطة وتخرج أسرع!)</span>
                  <span style={{ fontFamily: "JetBrains Mono, monospace", direction: "ltr", fontSize: 22, fontWeight: 800, color: "#BBF7D0" }}>
                    d_prop = {ms} ms (نفس لحظة الوصول!)
                  </span>
                </div>
                <svg viewBox="0 0 1660 120" style={{ width: "100%", height: 110 }}>
                  <line x1={160} y1={60} x2={1500} y2={60} stroke="#334155" strokeWidth={14} strokeLinecap="round" />
                  {[0, 1, 2, 3, 4].map((i) => (
                    <Truck key={i} x={Math.min(1520, leadX + i * 32)} y={60} color="#22C55E" index={i + 1} scale={0.85} />
                  ))}
                </svg>
              </div>
            </div>
          );
        })()}

        {/* ACT 5: Final Unified Equation Card */}
        {isAct5 && (() => {
          const pop = spring({ frame: frame - s5.startFrame, fps, config: { damping: 14 } });
          return (
            <div
              style={{
                flex: 1,
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                gap: 28,
                transform: `scale(${interpolate(pop, [0, 1], [0.92, 1])})`,
                opacity: pop,
              }}
            >
              <div style={{ fontSize: 38, fontWeight: 900, color: "#38BDF8" }}>
                القاعدة الذهبية في هندسة الشبكات (Kurose &amp; Ross 8e)
              </div>
              <div
                style={{
                  background: "rgba(56,189,248,0.12)",
                  border: "2.5px solid #38BDF8",
                  borderRadius: 24,
                  padding: "28px 56px",
                  fontFamily: "JetBrains Mono, monospace",
                  direction: "ltr",
                  fontSize: 44,
                  fontWeight: 900,
                  color: "#F8FAFC",
                }}
              >
                d_total = (L / R) + (d / s)
              </div>
              <div style={{ display: "flex", gap: 36, width: "100%", justifyContent: "center" }}>
                <div style={{ flex: 1, maxWidth: 680, background: "rgba(168,85,247,0.14)", border: "2px solid #A855F7", borderRadius: 20, padding: "22px 28px", textAlign: "center" }}>
                  <div style={{ fontSize: 28, fontWeight: 900, color: "#D8B4FE", marginBottom: 8 }}>زمن الإرسال (L / R)</div>
                  <div style={{ fontSize: 22, fontWeight: 700, color: "#E2E8F0" }}>يتحسّن بزيادة سرعة الإنترنت (عرض النطاق R)</div>
                </div>
                <div style={{ flex: 1, maxWidth: 680, background: "rgba(34,197,94,0.14)", border: "2px solid #22C55E", borderRadius: 20, padding: "22px 28px", textAlign: "center" }}>
                  <div style={{ fontSize: 28, fontWeight: 900, color: "#86EFAC", marginBottom: 8 }}>زمن الانتشار (d / s)</div>
                  <div style={{ fontSize: 22, fontWeight: 700, color: "#E2E8F0" }}>قانون فيزيائي تحكمه المسافة (d) وسرعة الضوء (s) فقط!</div>
                </div>
              </div>
            </div>
          );
        })()}
      </div>

      {/* Bottom Subtitle + Source Citation + Progress Bar */}
      <div
        style={{
          background: "rgba(15, 23, 42, 0.94)",
          border: "1.5px solid rgba(148, 163, 184, 0.28)",
          borderRadius: 20,
          padding: "16px 30px",
          display: "flex",
          flexDirection: "column",
          gap: 10,
        }}
      >
        <div style={{ fontSize: 28, fontWeight: 800, color: "#F8FAFC", lineHeight: 1.38 }}>
          {activeSeg.caption}
        </div>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
          <div style={{ fontFamily: "JetBrains Mono, monospace", direction: "ltr", fontSize: 15, color: "#38BDF8", fontWeight: 700 }}>
            Source: {activeSeg.citation}
          </div>
          <div style={{ width: 340, height: 8, background: "rgba(148,163,184,0.2)", borderRadius: 999, overflow: "hidden" }}>
            <div style={{ width: `${progressPct}%`, height: "100%", background: "linear-gradient(90deg, #38BDF8, #22C55E)" }} />
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
