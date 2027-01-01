/** Keeps the page with the voice, until the reader turns a page by hand. */
import { useCallback, useEffect, useState } from "react";
import type { Anchor } from "../../api/types";
import { isInside } from "../../core/places";
import type { Narration } from "../narration/useNarration";
import type { LayoutProps } from "./layout";
import type { usePlace } from "./usePlace";

interface Options {
  narration: Narration;
  place: ReturnType<typeof usePlace>;
  isOn: boolean;
  turnOn(): void;
}

export function useFollowVoice({ narration, place, isOn, turnOn }: Options) {
  const { narrator, sentence, isActive } = narration;
  const { goTo, report, shown } = place;
  const [isPaused, setPaused] = useState(false);

  useEffect(() => {
    if (!sentence || !isActive || !isOn || isPaused || !shown) return;
    const start: Anchor = { block: sentence.block, offset: sentence.start };
    const end: Anchor = { block: sentence.block, offset: sentence.end - 1 };
    if (!isInside(start, shown) && !isInside(end, shown)) goTo(start);
    // `shown` is left out on purpose: only a new sentence can leave the page.
  }, [sentence, isActive, isOn, isPaused, goTo]);

  const playHere = () => {
    setPaused(false);
    void narrator.playFrom(shown?.start ?? place.place);
  };

  return {
    isAway: !!narration.place && !!shown && !isInside(narration.place, shown),

    moveByHand: useCallback(
      (anchor: Anchor) => {
        setPaused(true);
        goTo(anchor);
      },
      [goTo],
    ),

    onShown: useCallback<LayoutProps["onShown"]>(
      (start, end, turned) => {
        if (turned) setPaused(true);
        report(start, end, turned);
      },
      [report],
    ),

    /** Going back to the voice also means staying with it. */
    returnToVoice() {
      setPaused(false);
      if (!isOn) turnOn();
      if (narration.place) goTo(narration.place);
    },

    play() {
      if (!narration.place) return playHere();
      setPaused(false);
      void narrator.resume();
    },

    playHere,
  };
}
