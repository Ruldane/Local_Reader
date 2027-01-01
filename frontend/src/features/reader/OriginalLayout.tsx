/** The pages of a PDF exactly as they were printed. */
import {
  GlobalWorkerOptions,
  getDocument,
  type PDFDocumentProxy,
  RenderingCancelledException,
} from "pdfjs-dist";
import workerUrl from "pdfjs-dist/build/pdf.worker.min.mjs?url";
import { useCallback, useEffect, useRef, useState } from "react";
import { fileUrl } from "../../api/library";
import { Button, Problem } from "../../design/controls";
import type { LayoutProps } from "./layout";
import styles from "./OriginalLayout.module.css";
import { usePageKeys } from "./usePageKeys";

GlobalWorkerOptions.workerSrc = workerUrl;
const HELPERS = {
  cMapUrl: "/pdf/cmaps/",
  standardFontDataUrl: "/pdf/standard_fonts/",
  wasmUrl: "/pdf/wasm/",
};

export function OriginalLayout({ details, command, onShown, onGoTo }: LayoutProps) {
  const starts = details.page_starts;
  const page = Math.max(
    0,
    starts.findLastIndex((start) => start <= command.anchor.block),
  );
  const { document: pdf, error } = usePdf(details.book.id);

  useEffect(() => {
    const end = starts[page + 1] ?? details.book.block_count - 1;
    onShown({ block: starts[page]!, offset: 0 }, { block: end, offset: 0 }, false);
  }, [details.book.block_count, onShown, page, starts]);

  const turn = useCallback(
    (direction: -1 | 1) => {
      const start = starts[page + direction];
      if (start !== undefined) onGoTo({ block: start, offset: 0 });
    },
    [onGoTo, page, starts],
  );
  const swipe = usePageKeys(turn);

  if (error) return <Problem error={error} />;
  return (
    <div className={styles.original} {...swipe}>
      {pdf && <PageImage pdf={pdf} number={page + 1} />}
      <nav className={styles.pager} aria-label="Pages">
        <Button look="plain" disabled={page === 0} onClick={() => turn(-1)}>
          Previous
        </Button>
        <span aria-live="polite">
          Page {page + 1} of {starts.length}
        </span>
        <Button look="plain" disabled={page === starts.length - 1} onClick={() => turn(1)}>
          Next
        </Button>
      </nav>
    </div>
  );
}

function usePdf(book: string) {
  const [state, setState] = useState<{ document?: PDFDocumentProxy; error?: Error }>({});
  useEffect(() => {
    const task = getDocument({ url: fileUrl(book), ...HELPERS });
    let isOpen = true;
    task.promise.then(
      (document) => isOpen && setState({ document }),
      (error: Error) => isOpen && setState({ error }),
    );
    return () => {
      isOpen = false;
      void task.destroy();
    };
  }, [book]);
  return state;
}

function PageImage({ pdf, number }: { pdf: PDFDocumentProxy; number: number }) {
  const frame = useRef<HTMLDivElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [size, setSize] = useState({ width: 0, height: 0 });

  useEffect(() => {
    const observer = new ResizeObserver(([entry]) => {
      const { width, height } = entry!.contentRect;
      setSize({ width, height });
    });
    observer.observe(frame.current!);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (!size.width) return;
    let cancel = () => {};
    let isCurrent = true;
    void pdf.getPage(number).then((page) => {
      if (!isCurrent || !canvas.current) return;
      const natural = page.getViewport({ scale: 1 });
      const fit = Math.min(size.width / natural.width, size.height / natural.height);
      const scale = Math.max(fit, Math.min(size.width / natural.width, 0.9));
      const viewport = page.getViewport({ scale: scale * devicePixelRatio });
      canvas.current.width = viewport.width;
      canvas.current.height = viewport.height;
      canvas.current.style.width = `${viewport.width / devicePixelRatio}px`;
      const drawing = page.render({ canvas: canvas.current, viewport });
      cancel = () => drawing.cancel();
      drawing.promise.catch((error: unknown) => {
        if (!(error instanceof RenderingCancelledException)) throw error;
      });
    });
    return () => {
      isCurrent = false;
      cancel();
    };
  }, [pdf, number, size]);

  return (
    <div ref={frame} className={styles.frame}>
      <canvas ref={canvas} role="img" aria-label={`Page ${number}`} />
    </div>
  );
}
