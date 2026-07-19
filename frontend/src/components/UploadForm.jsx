import { useRef, useState } from "react";

const initialFields = { owner_name: "", survey_number: "", village: "", land_area: "" };

export default function UploadForm({ busy, onSubmit }) {
  const inputRef = useRef(null);
  const [file, setFile] = useState(null);
  const [documentType, setDocumentType] = useState("rtc");
  const [fields, setFields] = useState(initialFields);
  const [showFields, setShowFields] = useState(false);

  const submit = (event) => {
    event.preventDefault();
    if (file) onSubmit({ file, documentType, fields });
  };

  return (
    <form className="upload-card" onSubmit={submit}>
      <div className="section-label">New verification</div>
      <h2>Upload a land record</h2>
      <p className="muted">PDF, PNG, or JPEG - maximum 20 MB</p>

      <label className="field-label" htmlFor="document-type">Document type</label>
      <select id="document-type" value={documentType} onChange={(e) => setDocumentType(e.target.value)}>
        <option value="rtc">RTC</option>
        <option value="sale_deed">Sale deed</option>
        <option value="mutation">Mutation record</option>
        <option value="survey_sketch">Survey sketch</option>
        <option value="ownership_certificate">Ownership certificate</option>
      </select>

      <button className={`dropzone ${file ? "has-file" : ""}`} type="button" onClick={() => inputRef.current?.click()}>
        <span className="upload-mark">UP</span>
        <strong>{file ? file.name : "Choose a document"}</strong>
        <span>{file ? `${(file.size / 1024 / 1024).toFixed(2)} MB` : "Click to browse from your device"}</span>
      </button>
      <input
        ref={inputRef}
        className="sr-only"
        type="file"
        accept=".pdf,.png,.jpg,.jpeg"
        onChange={(event) => setFile(event.target.files?.[0] || null)}
      />

      <button className="assisted-toggle" type="button" onClick={() => setShowFields(!showFields)}>
        {showFields ? "- Hide" : "+ Add"} known details <span>helps local testing</span>
      </button>
      {showFields && (
        <div className="field-grid">
          {Object.keys(fields).map((name) => (
            <label key={name}>
              <span>{name.replaceAll("_", " ")}</span>
              <input value={fields[name]} onChange={(e) => setFields({ ...fields, [name]: e.target.value })} />
            </label>
          ))}
        </div>
      )}

      <button className="primary" disabled={!file || busy} type="submit">
        {busy ? "Checking document..." : "Verify document"}
      </button>
    </form>
  );
}
