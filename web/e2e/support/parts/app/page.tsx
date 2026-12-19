import { Button, ButtonLink } from '@/components/button/button'
import { IconButton } from '@/components/button/icon-button'
import { Countdown } from '@/components/countdown/countdown'
import { EmptyState } from '@/components/empty-state/empty-state'
import { SelectField, TextArea, TextField } from '@/components/field/field'
import { Message } from '@/components/message/message'
import { SiteHeader } from '@/components/site-header/site-header'
import { Tag } from '@/components/tag/tag'
import { features } from '../features'
import { Dialogs } from '../dialogs'
import { NameForm } from '../name-form'
import styles from '../parts.module.css'

/** Every shared part in every state, for the tests. No part of the app itself. */
export default async function Parts({ searchParams }: PageProps<'/'>) {
  const { ends } = await searchParams
  const endsAt = typeof ends === 'string' ? ends : '2030-01-01T00:00:00Z'
  const now = new Date().getTime()
  return (
    <>
      <SiteHeader features={features} />
      <main>
        <h1>Shared parts</h1>
        <div className={styles.row}>
          <Button kind="primary">Primary</Button>
          <Button kind="primary" disabled>
            Primary, disabled
          </Button>
          <Button kind="primary" busy>
            Loading
          </Button>
          <Button>Secondary</Button>
          <Button disabled>Secondary, disabled</Button>
          <Button kind="danger">Destructive</Button>
          <ButtonLink href="/second">Link</ButtonLink>
          <IconButton icon="copy" label="Copy" />
        </div>
        <div className={styles.fields}>
          <TextField label="Field" hint="A hint." defaultValue="Leica M6 Classic" />
          <TextField label="Field, empty" placeholder="Any" />
          <TextField label="Field, disabled" disabled defaultValue="3 days" />
          <TextField label="Field, with an error" error="Enter a title of up to 80 characters." />
          <SelectField label="Select" error="Choose a category.">
            <option>Choose</option>
            <option>Cameras</option>
          </SelectField>
          <TextArea label="Text area" defaultValue="Rosewood shells." />
        </div>
        <NameForm />
        <Message>Plain message</Message>
        <Message kind="good">Good message</Message>
        <Message kind="warning">Warning message</Message>
        <Message kind="bad">Bad message</Message>
        <div className={styles.row}>
          <Tag>Plain tag</Tag>
          <Tag kind="good" icon="check">
            Good tag
          </Tag>
          <Tag kind="warning" icon="warn">
            Warning tag
          </Tag>
          <Tag kind="bad" icon="x">
            Bad tag
          </Tag>
        </div>
        <p data-testid="countdown">
          <Countdown endsAt={endsAt} now={now} />
        </p>
        <p data-testid="countdown-on-night" className={styles.night}>
          <Countdown endsAt={endsAt} now={now} onNight />
        </p>
        <EmptyState icon="heart" text="Nothing saved yet.">
          <ButtonLink kind="primary" href="/">
            See live auctions
          </ButtonLink>
        </EmptyState>
        <Dialogs />
      </main>
    </>
  )
}
