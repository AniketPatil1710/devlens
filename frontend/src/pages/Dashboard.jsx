import AskFollowUp from '../components/AskFollowUp'
import IdentityStrip from '../components/IdentityStrip'
import RepoRanking from '../components/RepoRanking'
import RoleMatch from '../components/RoleMatch'
import ScoreCards from '../components/ScoreCards'
import Summary from '../components/Summary'
import Timeline from '../components/Timeline'

export default function Dashboard({ report }) {
  const { username, evidence, inference, explanation } = report

  return (
    <div className="mx-auto max-w-6xl space-y-6 px-6 py-6">
      <IdentityStrip profile={evidence.profile} />
      <ScoreCards dimensionScores={inference.dimensionScores} />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Timeline commitFrequencyByMonth={inference.timeline.commitFrequencyByMonth} />
          <RepoRanking repoRanking={inference.repoRanking} />
        </div>
        <div className="space-y-6">
          <RoleMatch roleMatches={inference.roleMatches} />
          <Summary explanation={explanation} />
        </div>
      </div>
      <AskFollowUp username={username} />
    </div>
  )
}
