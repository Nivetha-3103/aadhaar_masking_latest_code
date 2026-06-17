const Cards = ({ stats }) => {
  const cardStyle = "flex-1 bg-white border-r border-gray-200 px-6 py-4 text-center last:border-r-0"

  return (
    <div className="w-full flex border border-gray-200 bg-white my-4">
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium">OmniDocs View Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.viewCount}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium w-40">OmniDocs Download Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.downloadCount}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium">Identification Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.identificationCount}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium">Masking Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.maskingCount}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium">Output Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.outputCount}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium">Upload Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.uploadCount}</p>
      </div>
      <div className={cardStyle}>
        <p className="text-gray-500 text-sm font-medium">Local Delete Count</p>
        <p className="text-gray-900 text-2xl font-medium">{stats.localDeleteCount}</p>
      </div>
    </div>
  )
}

export default Cards