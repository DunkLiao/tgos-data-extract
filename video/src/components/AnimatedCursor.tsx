import React from "react";
import { interpolate, useCurrentFrame } from "remotion";
import { COLORS } from "../theme";

export interface CursorWaypoint {
  frame: number;
  x: number;
  y: number;
  click?: boolean;
}

interface AnimatedCursorProps {
  waypoints: CursorWaypoint[];
}

export const AnimatedCursor: React.FC<AnimatedCursorProps> = ({ waypoints }) => {
  const frame = useCurrentFrame();
  if (waypoints.length === 0) return null;

  const first = waypoints[0];
  const last = waypoints[waypoints.length - 1];

  let x = first.x;
  let y = first.y;

  if (frame <= first.frame) {
    x = first.x;
    y = first.y;
  } else if (frame >= last.frame) {
    x = last.x;
    y = last.y;
  } else {
    for (let i = 0; i < waypoints.length - 1; i++) {
      const a = waypoints[i];
      const b = waypoints[i + 1];
      if (frame >= a.frame && frame <= b.frame) {
        const t = interpolate(frame, [a.frame, b.frame], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        });
        // Smooth cubic ease in-out
        const eased = t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
        x = a.x + (b.x - a.x) * eased;
        y = a.y + (b.y - a.y) * eased;
        break;
      }
    }
  }

  // Find active click ripple
  const activeClick = waypoints.find(
    (w) => w.click && frame >= w.frame && frame <= w.frame + 18
  );
  const rippleProgress = activeClick
    ? interpolate(frame, [activeClick.frame, activeClick.frame + 18], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;

  return (
    <div
      style={{
        position: "absolute",
        inset: 0,
        pointerEvents: "none",
        zIndex: 50,
      }}
    >
      {activeClick ? (
        <div
          style={{
            position: "absolute",
            left: activeClick.x - 24,
            top: activeClick.y - 24,
            width: 48,
            height: 48,
            borderRadius: "50%",
            border: `3px solid ${COLORS.frontendPrimary}`,
            transform: `scale(${0.4 + rippleProgress * 1.1})`,
            opacity: 1 - rippleProgress,
          }}
        />
      ) : null}

      <svg
        width={34}
        height={34}
        viewBox="0 0 24 24"
        style={{
          position: "absolute",
          left: x,
          top: y,
          filter: "drop-shadow(0 3px 6px rgba(0,0,0,0.45))",
          transform: activeClick && frame - activeClick.frame < 6 ? "scale(0.88)" : "scale(1)",
          transformOrigin: "top left",
        }}
      >
        <path
          d="M4 2 L4 19 L8.5 14.8 L11.5 21 L14.2 19.7 L11.2 13.5 L17.5 13.5 Z"
          fill="#FFFFFF"
          stroke="#0F172A"
          strokeWidth="1.6"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
};
