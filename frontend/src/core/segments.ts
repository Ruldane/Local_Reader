/** Cutting a block of text where its decoration changes: emphasis, highlights, narration. */
import { toUtf16 } from "./places";

export interface Layer {
  /** Code points, end excluded. */
  start: number;
  end: number;
  /** What the layer means, for example `em` or `highlight`. */
  kind: string;
  id?: string;
}

export interface Segment {
  start: number;
  text: string;
  layers: Layer[];
}

/** Return consecutive segments that together are exactly `text`. */
export function cutIntoSegments(text: string, layers: Layer[]): Segment[] {
  const useful = layers.filter((layer) => layer.start < layer.end);
  const edges = new Set([0, ...useful.flatMap((layer) => [layer.start, layer.end])]);
  const starts = [...edges].sort((a, b) => a - b);
  return starts
    .map((start, index) => {
      const end = starts[index + 1];
      return {
        start,
        text: text.slice(toUtf16(text, start), end === undefined ? undefined : toUtf16(text, end)),
        layers: useful.filter((layer) => layer.start <= start && layer.end > start),
      };
    })
    .filter((segment, index) => segment.text !== "" || (index === 0 && text === ""));
}
