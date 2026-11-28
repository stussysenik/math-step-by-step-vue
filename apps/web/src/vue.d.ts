import type { Directive } from "vue";

declare module "vue" {
  interface GlobalDirectives {
    vFeature: Directive<HTMLElement, string>;
  }
}
