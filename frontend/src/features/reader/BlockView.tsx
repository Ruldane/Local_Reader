/** One block of a book, with its emphasis, highlights and the sentence being spoken. */
import { type JSX, memo } from "react";
import { imageUrl } from "../../api/library";
import type { Block, Highlight } from "../../api/types";
import { coveredPart, lengthOf } from "../../core/places";
import { cutIntoSegments, type Layer } from "../../core/segments";
import type { Sentence } from "../../core/sentences";
import styles from "./BlockView.module.css";

export interface Decorations {
  highlights: Highlight[];
  spoken: Sentence | null;
}

interface Props {
  book: string;
  block: Block;
  decorations: Decorations;
}

export const BlockView = memo(BlockContent, (before, after) => {
  // A new spoken sentence only concerns the block it leaves and the block it enters.
  const number = after.block.number;
  const spokenHere = (p: Props) =>
    p.decorations.spoken?.block === number ? p.decorations.spoken : null;
  return (
    before.block === after.block &&
    before.decorations.highlights === after.decorations.highlights &&
    spokenHere(before) === spokenHere(after)
  );
});

function BlockContent({ book, block, decorations }: Props) {
  const { number, kind } = block;
  switch (kind) {
    case "image":
      return (
        <figure data-block={number} className={styles.figure}>
          <img src={imageUrl(book, block.asset!)} alt={block.text} />
        </figure>
      );
    case "divider":
      return <hr data-block={number} className={styles.divider} />;
    case "scan":
      return (
        <p data-block={number} className={styles.scan} data-empty>
          Page {block.page} is an image without text. Choose “Original pages” in Look to see it.
        </p>
      );
    default: {
      const Tag = tagOf(block);
      return (
        <Tag data-block={number} className={styles[kind]} dir="auto">
          <Text block={block} decorations={decorations} />
        </Tag>
      );
    }
  }
}

function Text({ block, decorations }: { block: Block; decorations: Decorations }) {
  const segments = cutIntoSegments(block.text, layersOf(block, decorations));
  return segments.map((segment) => {
    if (segment.layers.length === 0) return segment.text;
    const highlight = segment.layers.findLast((layer) => layer.kind === "highlight");
    const has = (kind: string) => segment.layers.some((layer) => layer.kind === kind) || undefined;
    const color = decorations.highlights.find((h) => h.id === highlight?.id)?.color;
    return (
      <span
        key={segment.start}
        className={styles.segment}
        data-em={has("em")}
        data-strong={has("strong")}
        data-spoken={has("spoken")}
        data-highlight={highlight?.id}
        data-color={color}
      >
        {segment.text}
      </span>
    );
  });
}

function layersOf(block: Block, { highlights, spoken }: Decorations): Layer[] {
  const length = lengthOf(block.text);
  const layers: Layer[] = block.marks.map((mark) => ({ ...mark, kind: mark.style }));
  for (const highlight of highlights) {
    const part = coveredPart(highlight.span, block.number, length);
    if (part) layers.push({ ...part, kind: "highlight", id: highlight.id });
  }
  if (spoken?.block === block.number) {
    layers.push({ start: spoken.start, end: spoken.end, kind: "spoken" });
  }
  return layers;
}

function tagOf(block: Block): keyof JSX.IntrinsicElements {
  if (block.kind === "heading") return block.level <= 1 ? "h2" : "h3";
  if (block.kind === "quote") return "blockquote";
  return block.kind === "code" ? "pre" : "p";
}
