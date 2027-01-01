/** What every page layout receives and reports. Layouts never save anything themselves. */
import type { Anchor, Block, BookDetails } from "../../api/types";
import type { Decorations } from "./BlockView";

/** A request to show a place. A new `key` means a new request, even for the same place. */
export interface Command {
  anchor: Anchor;
  key: number;
}

export interface LayoutProps {
  details: BookDetails;
  command: Command;
  decorations: Decorations;
  /**
   * The text now on screen. `turned` is true when the reader moved there inside the layout,
   * and false when the layout only obeyed a command or adapted to a new size.
   */
  onShown(start: Anchor, end: Anchor, turned: boolean): void;
  /** Ask to show another place, for example the next chapter. */
  onGoTo(anchor: Anchor): void;
}

/** Far beyond any paragraph: layouts bring it back to the last page of the block. */
export const END_OF_BLOCK = 1_000_000;

export const lastPlaceOf = (block: Block, length: number): Anchor => ({
  block: block.number,
  offset: length,
});
