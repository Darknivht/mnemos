/**
 * KnowledgeScene — the hero 3D knowledge structure (js, lazy-loaded).
 *
 * An abstract lattice of connected nodes representing documents, notes,
 * evidence, agents and answers orbiting a luminous core ("memory").
 * - Controlled slow rotation + cursor-responsive camera parallax.
 * - Thin luminous lines, refined emissive materials, fog depth.
 * - Pauses when offscreen; disposed on unmount; static SVG fallback when
 *   WebGL is unavailable or reduced motion is preferred.
 *
 * This is a brand visualization, not live backend data (labelled as such).
 */
import { useEffect, useRef, useState } from "react";
import type * as BabylonTypes from "@babylonjs/core";

interface KnowledgeSceneProps {
  className?: string;
  height?: number;
}

export default function KnowledgeScene({ className, height = 460 }: KnowledgeSceneProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [failed, setFailed] = useState(
    () =>
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
  );

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || failed) return;

    let disposed = false;
    let cleanup: (() => void) | undefined;

    (async () => {
      try {
        // Tree-shakeable deep imports: only the modules this scene uses.
        const { Engine } = await import("@babylonjs/core/Engines/engine");
        const { Scene } = await import("@babylonjs/core/scene");
        const { ArcRotateCamera } = await import("@babylonjs/core/Cameras/arcRotateCamera");
        const { Vector3, Color3, Color4 } = await import("@babylonjs/core/Maths/math");
        const { HemisphericLight } = await import("@babylonjs/core/Lights/hemisphericLight");
        const { PointLight } = await import("@babylonjs/core/Lights/pointLight");
        const { GlowLayer } = await import("@babylonjs/core/Layers/glowLayer");
        const { MeshBuilder } = await import("@babylonjs/core/Meshes/meshBuilder");
        const { StandardMaterial } = await import("@babylonjs/core/Materials/standardMaterial");
        await import("@babylonjs/core/Meshes/Builders/sphereBuilder");
        await import("@babylonjs/core/Meshes/Builders/linesBuilder");
        if (disposed || !canvas) return;

        const engine = new Engine(canvas, true, {
          antialias: true,
          adaptToDeviceRatio: true,
          powerPreference: "high-performance",
        });
        const scene = new Scene(engine);
        scene.clearColor = new Color4(0, 0, 0, 0);
        scene.fogMode = Scene.FOGMODE_EXP2;
        scene.fogDensity = 0.012;
        scene.fogColor = new Color3(0.04, 0.05, 0.05);

        const camera = new ArcRotateCamera(
          "cam",
          Math.PI / 2.2,
          Math.PI / 2.4,
          26,
          Vector3.Zero(),
          scene,
        );
        camera.lowerRadiusLimit = 20;
        camera.upperRadiusLimit = 32;
        camera.attachControl(canvas, true);
        camera.inputs.removeByType("ArcRotateCameraKeyboardMoveInput");
        camera.panningSensibility = 0; // no panning; rotation only
        camera.wheelPrecision = 40;
        // Decorative visualization: keep it out of the tab order.
        canvas.tabIndex = -1;

        const hemi = new HemisphericLight("hemi", new Vector3(0, 1, 0), scene);
        hemi.intensity = 0.35;
        const point = new PointLight("point", new Vector3(0, 0, 0), scene);
        point.intensity = 0.9;
        point.diffuse = new Color3(0.45, 0.85, 0.72);

        const glow = new GlowLayer("glow", scene, { blurKernelSize: 48 });
        glow.intensity = 0.7;

        // Core "memory" sphere.
        const core = MeshBuilder.CreateSphere("core", { diameter: 3.2, segments: 32 }, scene);
        const coreMat = new StandardMaterial("coreMat", scene);
        coreMat.emissiveColor = new Color3(0.28, 0.62, 0.52);
        coreMat.diffuseColor = new Color3(0.05, 0.1, 0.09);
        coreMat.specularColor = new Color3(0.2, 0.4, 0.35);
        core.material = coreMat;

        // Node palette (matches design tokens' node colours).
        const palette = [
          new Color3(0.44, 0.83, 0.71), // document
          new Color3(0.7, 0.62, 0.86), // note
          new Color3(0.88, 0.75, 0.52), // evidence
          new Color3(0.56, 0.72, 0.91), // agent
          new Color3(0.5, 0.88, 0.78), // answer
        ];

        const nodes: BabylonTypes.Mesh[] = [];
        const nodeCount = 42;
        for (let i = 0; i < nodeCount; i++) {
          const phi = Math.acos(1 - (2 * (i + 0.5)) / nodeCount);
          const theta = Math.PI * (1 + Math.sqrt(5)) * i;
          const radius = 8.5 + (i % 3) * 1.6;
          const pos = new Vector3(
            radius * Math.sin(phi) * Math.cos(theta),
            radius * Math.cos(phi) * 0.72,
            radius * Math.sin(phi) * Math.sin(theta),
          );
          const size = 0.34 + (i % 4) * 0.1;
          const node = MeshBuilder.CreateSphere(`n${i}`, { diameter: size, segments: 12 }, scene);
          node.position = pos;
          const mat = new StandardMaterial(`m${i}`, scene);
          const color = palette[i % palette.length] ?? palette[0]!;
          mat.emissiveColor = color.scale(0.75);
          mat.diffuseColor = color.scale(0.15);
          node.material = mat;
          nodes.push(node);
        }

        // Luminous connections: core→node and nearest-neighbour links.
        const lines: BabylonTypes.LinesMesh[] = [];
        const linkMat = new Color3(0.3, 0.55, 0.48);
        nodes.forEach((node, i) => {
          const line = MeshBuilder.CreateLines(
            `l${i}`,
            { points: [Vector3.Zero(), node.position] },
            scene,
          );
          line.color = linkMat;
          line.alpha = 0.22;
          lines.push(line);
          if (i > 0 && i % 2 === 0) {
            const prev = nodes[i - 1];
            if (!prev) return;
            const link = MeshBuilder.CreateLines(
              `ll${i}`,
              { points: [prev.position, node.position] },
              scene,
            );
            link.color = linkMat;
            link.alpha = 0.14;
            lines.push(link);
          }
        });

        // Cursor parallax target.
        let targetAlpha = camera.alpha;
        let targetBeta = camera.beta;
        const onPointer = (event: PointerEvent) => {
          const rect = canvas.getBoundingClientRect();
          const nx = (event.clientX - rect.left) / rect.width - 0.5;
          const ny = (event.clientY - rect.top) / rect.height - 0.5;
          targetAlpha = Math.PI / 2.2 + nx * 0.35;
          targetBeta = Math.PI / 2.4 + ny * 0.2;
        };
        canvas.addEventListener("pointermove", onPointer);

        let visible = true;
        const observer = new IntersectionObserver(
          (entries) => {
            visible = entries[0]?.isIntersecting ?? true;
          },
          { threshold: 0.05 },
        );
        observer.observe(canvas);

        let t = 0;
        engine.runRenderLoop(() => {
          if (!visible) return;
          t += engine.getDeltaTime() * 0.001;
          core.rotation.y = t * 0.12;
          const pulse = 1 + Math.sin(t * 1.4) * 0.03;
          core.scaling.setAll(pulse);
          nodes.forEach((node, i) => {
            node.position.y += Math.sin(t * 0.8 + i) * 0.0018;
          });
          camera.alpha += (targetAlpha - camera.alpha) * 0.04;
          camera.beta += (targetBeta - camera.beta) * 0.04;
          scene.render();
        });

        const onResize = () => engine.resize();
        window.addEventListener("resize", onResize);

        cleanup = () => {
          canvas.removeEventListener("pointermove", onPointer);
          window.removeEventListener("resize", onResize);
          observer.disconnect();
          engine.stopRenderLoop();
          scene.dispose();
          engine.dispose();
        };
      } catch {
        if (!disposed) setFailed(true);
      }
    })();

    return () => {
      disposed = true;
      cleanup?.();
    };
  }, [failed]);

  if (failed) {
    return <StaticFallback className={className} height={height} />;
  }

  return (
    <canvas
      ref={canvasRef}
      className={className}
      style={{ width: "100%", height, display: "block", touchAction: "pan-y" }}
      aria-label="Animated visualization of a knowledge network: documents, notes, evidence and agents connected around a central memory core"
      role="img"
    />
  );
}

/** High-quality static SVG fallback (reduced motion / no WebGL). */
export function StaticFallback({ className, height = 460 }: KnowledgeSceneProps) {
  const nodes = Array.from({ length: 26 }, (_, i) => {
    const angle = (i / 26) * Math.PI * 2;
    const radius = 120 + (i % 3) * 34;
    return {
      x: 300 + Math.cos(angle) * radius,
      y: 230 + Math.sin(angle) * radius * 0.62,
      r: 3 + (i % 4),
      color: ["#6fd3b4", "#b39ddb", "#e0c084", "#8fb8e8", "#7fe0c8"][i % 5],
    };
  });
  return (
    <svg
      className={className}
      viewBox="0 0 600 460"
      style={{ width: "100%", height }}
      role="img"
      aria-label="Knowledge network illustration: documents, notes, evidence and agents connected around a central memory core"
    >
      <defs>
        <radialGradient id="coreGlow" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#6fd3b4" stopOpacity="0.9" />
          <stop offset="100%" stopColor="#6fd3b4" stopOpacity="0" />
        </radialGradient>
      </defs>
      {nodes.map((n, i) => (
        <line
          key={`l${i}`}
          x1="300"
          y1="230"
          x2={n.x}
          y2={n.y}
          stroke="#3a5f54"
          strokeOpacity="0.3"
          strokeWidth="1"
        />
      ))}
      <circle cx="300" cy="230" r="90" fill="url(#coreGlow)" />
      <circle cx="300" cy="230" r="26" fill="#1f6f5c" />
      <circle cx="300" cy="230" r="26" fill="none" stroke="#6fd3b4" strokeOpacity="0.6" />
      {nodes.map((n, i) => (
        <circle key={`n${i}`} cx={n.x} cy={n.y} r={n.r} fill={n.color} fillOpacity="0.85" />
      ))}
    </svg>
  );
}
