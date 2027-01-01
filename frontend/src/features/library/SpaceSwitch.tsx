/** The two ways into the library. Links, so that each space can be opened or bookmarked. */
import type { Space } from "../../api/types";
import { SPACES } from "../../core/spaces";
import { goTo } from "../../platform/navigation";
import styles from "./SpaceSwitch.module.css";

const ORDER: Space[] = ["books", "documents"];

export function SpaceSwitch({ current }: { current: Space }) {
  return (
    <nav className={styles.switch} aria-label="Library">
      {ORDER.map((space) => (
        <a
          key={space}
          href={SPACES[space].path}
          aria-current={space === current ? "page" : undefined}
          onClick={(event) => {
            if (event.ctrlKey || event.metaKey || event.shiftKey) return;
            event.preventDefault();
            goTo(SPACES[space].path);
          }}
        >
          {SPACES[space].name}
        </a>
      ))}
    </nav>
  );
}
