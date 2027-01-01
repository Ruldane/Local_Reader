/** PDF.js needs fonts, character maps and image decoders beside the page. They stay local. */
import { cp } from "node:fs/promises";

for (const folder of ["cmaps", "standard_fonts", "wasm"]) {
  await cp(`node_modules/pdfjs-dist/${folder}`, `public/pdf/${folder}`, { recursive: true });
}
