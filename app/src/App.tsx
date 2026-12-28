import { useState } from 'react';
import { BodyTab } from './features/explore/BodyTab';
import type { ReviewDraft } from './features/explore/review';
import { PlanTab } from './features/plan/PlanTab';
import { bodyChoice } from './lib/bodyChoice';
import type { BodyId, MuscleId } from './types';

const TABS = [
  { id: 'body', label: 'Body' },
  { id: 'plan', label: 'Plan' },
] as const;

type TabId = (typeof TABS)[number]['id'];

export function App() {
  const [tab, setTab] = useState<TabId>('body');
  // Kept here so the chosen muscle is still chosen after a visit to the Plan tab.
  const [muscle, setMuscle] = useState<MuscleId | null>(null);
  const [body, setBody] = useState<BodyId>(bodyChoice.getBody);
  const [reviews, setReviews] = useState<Partial<Record<BodyId, ReviewDraft>>>({});

  function pickBody(id: BodyId) {
    setBody(id);
    bodyChoice.saveBody(id);
  }

  return (
    <>
      <div className="app">
        <main className="screen">
          {tab === 'body' ? (
            <BodyTab selected={muscle} onSelect={setMuscle} body={body} onBody={pickBody}
              draft={reviews[body]} onReview={(draft) => setReviews({ ...reviews, [body]: draft })} />
          ) : (
            <PlanTab />
          )}
        </main>
        <nav className="tabs" aria-label="Main">
          {TABS.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              className="tab"
              aria-current={tab === id ? 'page' : undefined}
              onClick={() => setTab(id)}
            >
              {label}
            </button>
          ))}
        </nav>
      </div>
      <p className="turn-upright">Turn your phone upright</p>
    </>
  );
}
