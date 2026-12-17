import { Fragment, useId } from "react";

export type FlowBlockTone = "default" | "plant" | "fuzzy" | "controller" | "delay";

export type FlowBlock = {
  id: string;
  title: string;
  detail?: string;
  tone?: FlowBlockTone;
};

type Props = {
  caption: string;
  description: string;
  inputLabel: string;
  outputLabel: string;
  blocks: FlowBlock[];
  feedback?: string;
};

export default function BlockFlow({
  caption,
  description,
  inputLabel,
  outputLabel,
  blocks,
  feedback,
}: Props) {
  const captionId = useId();
  return (
    <figure className="diagram-figure" aria-labelledby={captionId}>
      <figcaption id={captionId}>{caption}</figcaption>
      <div className="diagram-flow" role="img" aria-label={description}>
        <span className="diagram-terminal">{inputLabel}</span>
        {blocks.map((block) => (
          <Fragment key={block.id}>
            <span className="diagram-arrow" aria-hidden="true">
              →
            </span>
            <span className={`diagram-node diagram-node-${block.tone ?? "default"}`}>
              <span className="diagram-node-title">{block.title}</span>
              {block.detail ? (
                <span className="diagram-node-detail">{block.detail}</span>
              ) : null}
            </span>
          </Fragment>
        ))}
        {blocks.length > 0 ? (
          <span className="diagram-arrow" aria-hidden="true">
            →
          </span>
        ) : null}
        <span className="diagram-terminal">{outputLabel}</span>
      </div>
      {feedback ? <p className="diagram-feedback">{feedback}</p> : null}
    </figure>
  );
}
