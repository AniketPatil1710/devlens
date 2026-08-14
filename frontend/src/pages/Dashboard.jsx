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
    <div className="mx-auto max-w-4xl px-6">
      <IdentityStrip profile={evidence.profile} />
      <ScoreCards dimensionScores={inference.dimensionScores} />
      <RoleMatch roleMatches={inference.roleMatches} />
      <RepoRanking repoRanking={inference.repoRanking} />
      <Timeline commitFrequencyByMonth={inference.timeline.commitFrequencyByMonth} />
      <Summary explanation={explanation} />
      <AskFollowUp username={username} />
    </div>
  )
}
