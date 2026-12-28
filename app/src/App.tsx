import { useRef, useState } from 'react';
import { EVERYTHING, ExercisesTab, type Browsing } from './features/exercises/ExercisesTab';
import { BodyTab, type Exploring } from './features/explore/BodyTab';
import { PlanTab } from './features/plan/PlanTab';
import { bodyChoice } from './lib/bodyChoice';
import type { BodyId } from './types';

const TABS = [
  { id: 'body', label: 'Body' },
  { id: 'exercises', label: 'Exercises' },
  { id: 'plan', label: 'Plan' },
] as const;

type TabId = (typeof TABS)[number]['id'];

export function App() {
  const [tab, setTab] = useState<TabId>('body');
  // Kept here so each tab is as the user left it after a visit to another tab.
  const [exploring, setExploring] = useState<Exploring>({ muscle: null, sheet: false, open: null });
  const [browsing, setBrowsing] = useState<Browsing>(EVERYTHING);
  const sheetTop = useRef(0);
  const listTop = useRef(0);
  const [body, setBody] = useState<BodyId>(bodyChoice.getBody);

  function pickBody(id: BodyId) {
    setBody(id);
    bodyChoice.saveBody(id);
  }

  return (
    <div className="app">
      <main className="screen">
        {tab === 'body' && (
          <BodyTab exploring={exploring} onExplore={setExploring} top={sheetTop} body={body} onBody={pickBody} />
        )}
        {tab === 'exercises' && (
          <ExercisesTab browsing={browsing} onBrowse={setBrowsing} top={listTop} body={body} />
        )}
        {tab === 'plan' && <PlanTab />}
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
  );
}
