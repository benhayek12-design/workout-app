import './Switch.css';

interface SwitchProps<Id extends string> {
  /** Read out by VoiceOver. */
  label: string;
  options: readonly { id: Id; label: string }[];
  value: Id;
  onChange: (id: Id) => void;
}

/** Two choices side by side. One is always on. */
export function Switch<Id extends string>({ label, options, value, onChange }: SwitchProps<Id>) {
  return (
    <div className="switch" role="group" aria-label={label}>
      {options.map((option) => (
        <button key={option.id} type="button" aria-pressed={option.id === value} onClick={() => onChange(option.id)}>
          {option.label}
        </button>
      ))}
    </div>
  );
}
