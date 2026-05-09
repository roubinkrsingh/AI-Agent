import JsxParser from "react-jsx-parser";

import { rechartsComponents } from "../lib/rechartsComponents";

const blacklistedAttrs = [
  "dangerouslySetInnerHTML",
  "onClick",
  "onChange",
  "onMouseEnter",
  "onMouseLeave",
  "onSubmit"
];

export function DynamicChartRenderer({ jsx, data }) {
  if (!jsx) {
    return (
      <div className="flex h-[360px] items-center justify-center rounded-3xl border border-dashed border-white/10 bg-slate-950/50 text-sm text-slate-400">
        Generate a chart to preview the validated JSX output.
      </div>
    );
  }

  return (
    <div className="h-[360px] w-full rounded-3xl bg-slate-950/50 p-3">
      <JsxParser
        allowUnknownElements={false}
        blacklistedAttrs={blacklistedAttrs}
        bindings={{ data }}
        components={rechartsComponents}
        componentsOnly
        jsx={jsx}
        renderInWrapper={false}
      />
    </div>
  );
}

