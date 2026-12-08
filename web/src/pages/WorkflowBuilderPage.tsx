import { useParams } from 'react-router'

export default function WorkflowBuilderPage() {
  const { id } = useParams()
  return <h1>Builder: workflow {id}</h1>
}