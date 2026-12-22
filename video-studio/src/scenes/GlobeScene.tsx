import React, {useEffect, useMemo, useRef} from "react";
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from "remotion";
import {ThreeCanvas} from "@remotion/three";
import * as THREE from "three";
import ThreeGlobe from "three-globe";
import {feature} from "topojson-client";
import land110m from "world-atlas/land-110m.json";

const GlobeObject: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps, durationInFrames} = useVideoConfig();
  const group = useRef<THREE.Group>(null);

  const globe = useMemo(() => {
    const g = new ThreeGlobe()
      .showGlobe(true)
      .globeImageUrl("//unpkg.com/three-globe/example/img/earth-dark.jpg")
      .bumpImageUrl("//unpkg.com/three-globe/example/img/earth-topology.png")
      .showAtmosphere(true)
      .atmosphereColor("#7dd3fc")
      .atmosphereAltitude(0.18);

    // Add land polygons from world-atlas (local data, no fetch needed at runtime)
    try {
      const land = feature(land110m as any, (land110m as any).objects.land) as any;
      const polygons = land.type === "FeatureCollection" ? land.features : [land];
      g.polygonsData(polygons)
        .polygonCapColor(() => "rgba(120, 200, 255, 0.18)")
        .polygonSideColor(() => "rgba(80, 160, 255, 0.05)")
        .polygonStrokeColor(() => "rgba(140, 220, 255, 0.55)");
    } catch {
      // Fallback: globe still renders without polygons
    }

    const material = g.globeMaterial() as THREE.MeshPhongMaterial;
    material.color = new THREE.Color("#0b1f3a");
    material.emissive = new THREE.Color("#071427");
    material.emissiveIntensity = 0.6;
    material.shininess = 0.7;
    return g;
  }, []);

  useEffect(() => {
    if (group.current) {
      group.current.add(globe);
    }
    return () => {
      if (group.current) group.current.remove(globe);
    };
  }, [globe]);

  const t = frame / fps;
  const rotY = interpolate(frame, [0, durationInFrames], [0.2, Math.PI * 2 + 0.2]);
  const rotX = 0.35 + Math.sin(t * 0.3) * 0.05;
  const camZ = interpolate(frame, [0, durationInFrames], [320, 280], {extrapolateRight: "clamp"});

  return (
    <>
      <color attach="background" args={["#050b14"]} />
      <ambientLight intensity={0.9} color="#b8ddff" />
      <directionalLight position={[-200, 120, 200]} intensity={1.5} color="#ffffff" />
      <pointLight position={[200, 100, 150]} intensity={0.8} color="#7dd3fc" />
      <group ref={group} rotation={[rotX, rotY, 0]} />
      <perspectiveCamera makeDefault fov={45} position={[0, 0, camZ]} />
    </>
  );
};

export const GlobeScene: React.FC = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const opacity = interpolate(frame, [0, 20, durationInFrames - 20, durationInFrames], [0, 1, 1, 0]);

  return (
    <AbsoluteFill style={{backgroundColor: "#050b14", opacity}}>
      <ThreeCanvas
        width={1080}
        height={1920}
        dpr={1}
        gl={{antialias: true, powerPreference: "low-power"}}
        camera={{position: [0, 0, 300], fov: 45}}
      >
        <GlobeObject />
      </ThreeCanvas>
      {/* vignette */}
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at center, rgba(0,0,0,0) 35%, rgba(0,0,0,0.55) 100%)",
        }}
      />
    </AbsoluteFill>
  );
};
