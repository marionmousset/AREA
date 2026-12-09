export default function XssTest({ subject }: { subject: string }) {
  return <p dangerouslySetInnerHTML={{ __html: subject }} />
}