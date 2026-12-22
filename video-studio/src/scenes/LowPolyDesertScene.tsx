import React, {useMemo} from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {ThreeCanvas} from "@remotion/three";
import * as THREE from "three";
import {EffectComposer, Bloom} from "@react-three/postprocessing";

const Desert: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const t = frame / fps;

  const dunes = useMemo(() => {
    return new Array(18).fill(0).map((_, i) => {
      const x = (i % 6) * 2.2 - 5.5;
      const z = -Math.floor(i / 6) * 2.4 - 1.5;
      const h = 0.5 + ((i * 37) % 10) / 18;
      const s = 1.2 + ((i * 13) % 10) / 14;
      return {x, z, h, s, phase: i * 0.4};
    });
  }, []);

  const camY = interpolate(frame, [0, durationInFrames], [2.8, 2.2], {
    extrapolateRight: "clamp",
  });
  const camZ = interpolate(frame, [0, durationInFrames], [8, 6.2], {
    extrapolateRight: "clamp",
  });
  const camX = Math.sin(t * 0.15) * 0.6;

  return (
    <>
      <color attach="background" args={["#f2c98a"]} />
      <fog attach="fog" args={["#f2c98a", 6, 18]} />
      <ambientLight intensity={0.75} color="#ffdca8" />
      <directionalLight
        position={[5, 6, 3]}
        intensity={1.8}
        color="#fff1d6"
      />
      <directionalLight position={[-4, 2, -2]} intensity={0.25} color="#ffb36b" />

      <group rotation={[0, Math.sin(t * 0.08) * 0.08, 0]}>
        {/* Ground */}
        <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.4, -4]}>
          <planeGeometry args={[30, 30, 1, 1]} />
          <meshStandardMaterial color="#e6b86a" flatShading />
        </mesh>

        {dunes.map((d, i) => {
          const bob = Math.sin(t * 0.5 + d.phase) * 0.03;
          return (
            <mesh
              key={i}
              position={[d.x, -0.1 + d.h * 0.35 + bob, d.z]}
              scale={[d.s, d.h, d.s]}
            >
              <coneGeometry args={[1, 1, 5]} />
              <meshStandardMaterial
                color={i % 3 === 0 ? "#d9a85d" : i % 3 === 1 ? "#e8bf74" : "#c99652"}
                flatShading
              />
            </mesh>
          );
        })}

        {/* Sun */}
        <mesh position={[3.5, 3.8, -8]}>
          <circleGeometry args={[1.1, 32]} />
          <meshBasicMaterial color="#ffdf9a" />
        </mesh>

        {/* Minimal "pyramid" markers */}
        <mesh position={[-2.4, 0.2, -3.2]} scale={[1.2, 1.2, 1.2]}>
          <coneGeometry args={[1, 1.4, 4]} />
          <meshStandardMaterial color="#d49a54" flatShading />
        </mesh>
        <mesh position={[2.8, -0.05, -4.5]} scale={[0.9, 0.9, 0.9]}>
          <coneGeometry args={[1, 1.2, 4]} />
          <meshStandardMaterial color="#cf9350" flatShading />
        </mesh>
      </group>

      <perspectiveCamera makeDefault fov={50} position={[camX, camY, camZ]} />
      <EffectComposer>
        <Bloom intensity={0.45} luminanceThreshold={0.75} luminanceSmoothing={0.2} />
      </EffectComposer>
    </>
  );
};

export const LowPolyDesertScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const opacity = interpolate(frame, [0, 20, durationInFrames - 20, durationInFrames], [0, 1, 1, 0]);

  return (
    <AbsoluteFill style={{backgroundColor: "#f2c98a", opacity}}>
      <ThreeCanvas
        width={1080}
        height={1920}
        dpr={1}
        gl={{antialias: true, powerPreference: "low-power"}}
        camera={{position: [0, 2.5, 7], fov: 50}}
      >
        <Desert />
      </ThreeCanvas>
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(255,235,190,0.18) 0%, rgba(0,0,0,0) 35%, rgba(0,0,0,0.25) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
