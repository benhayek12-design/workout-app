const paths = {
  Person: 'M16 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0ZM4 21v-1a6 6 0 0 1 6-6h4a6 6 0 0 1 6 6v1',
  Chevron: 'M5 15.5 12 8.5l7 7',
  Check: 'M5 12l5 5L20 7',
  Back: 'M15.5 5 8.5 12l7 7',
  Down: 'M5 8.5l7 7 7-7',
  Close: 'M6 6l12 12M18 6 6 18',
  Pause: 'M9 5.5v13M15 5.5v13',
  Play: 'M8 5.5v13l10.5-6.5Z',
};

export function Icon({ name }: { name: keyof typeof paths }) {
  return <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none"
    stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d={paths[name]} />
  </svg>;
}
