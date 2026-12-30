import { useRef, type HTMLAttributes } from "react";
import { motion, useMotionValue, useSpring, useTransform } from "framer-motion";
import { useRichMotion } from "@/lib/useFinePointer";
import { cn } from "@/lib/cn";

/** A glass card that tilts toward the pointer in 3D and shows a soft spotlight. Plain card on touch / reduced motion. */
export function TiltCard({ className, children, max = 7, ...rest }: HTMLAttributes<HTMLDivElement> & { max?: number }) {
  const rich = useRichMotion();
  const ref = useRef<HTMLDivElement>(null);
  const px = useMotionValue(0.5);
  const py = useMotionValue(0.5);
  const sx = useSpring(px, { stiffness: 200, damping: 20 });
  const sy = useSpring(py, { stiffness: 200, damping: 20 });
  const rotateY = useTransform(sx, [0, 1], [-max, max]);
  const rotateX = useTransform(sy, [0, 1], [max, -max]);
  const base = cn("glass spotlight rounded-2xl", className);
  if (!rich) return <div className={base} {...rest}>{children}</div>;
  return (
    <motion.div
      ref={ref}
      className={base}
      style={{ rotateX, rotateY, transformPerspective: 900, transformStyle: "preserve-3d" }}
      onPointerMove={(e) => {
        const r = ref.current!.getBoundingClientRect();
        const fx = (e.clientX - r.left) / r.width;
        const fy = (e.clientY - r.top) / r.height;
        px.set(fx);
        py.set(fy);
        ref.current!.style.setProperty("--mx", `${fx * 100}%`);
        ref.current!.style.setProperty("--my", `${fy * 100}%`);
      }}
      onPointerLeave={() => {
        px.set(0.5);
        py.set(0.5);
      }}
      {...(rest as object)}
    >
      {children}
    </motion.div>
  );
}
