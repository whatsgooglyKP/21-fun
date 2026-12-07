package com.whatsgooglykp.twentyonefun.app.content

/**
 * Who wrote/said a card's line, derived ONLY from the bank's own `phrase.source` string
 * (e.g. "O. Henry, Sixes and Sevens (Project Gutenberg eBook #2851) (public domain)" or
 * "John F. Kennedy, Inaugural Address, 1961 (public domain)"). Nothing is invented: if the
 * string has no "Author, Work" shape, [author] stays null and the whole string is the work.
 */
data class Attribution(
    val author: String?,
    val work: String?,
    val year: String?,
    val note: String?,
    val url: String?,
) {
    /** "O. Henry, Sixes and Sevens" / "John F. Kennedy, Inaugural Address, 1961". */
    val line: String get() = listOfNotNull(author, work, year).joinToString(", ")

    /** Smaller second line: provenance plus the public-domain status. */
    val detail: String get() = listOfNotNull(note, "public domain").joinToString(" · ")

    companion object {
        private val publicDomain = Regex("""\s*\(public domain\)""", RegexOption.IGNORE_CASE)
        private val gutenberg = Regex("""\s*\(Project Gutenberg eBook #(\d+)\)""")
        private val govWork = Regex("""\s*\(US government work\)""")
        private val yearTail = Regex("""^(.*),\s*((?:c\.\s*)?\d{3,4}(?:\s*[-–]\s*\d{2,4})?)(?:\s*\(([^()]+)\))?$""")

        fun parse(source: String, url: String? = null): Attribution {
            var s = source.trim()
            val notes = mutableListOf<String>()
            gutenberg.find(s)?.let { notes += "Project Gutenberg #${it.groupValues[1]}"; s = s.replace(it.value, "") }
            if (govWork.containsMatchIn(s)) { notes += "US government work"; s = s.replace(govWork, "") }
            s = s.replace(publicDomain, "").trim().trimEnd(',').trim()
            var year: String? = null
            yearTail.matchEntire(s)?.let { m ->
                year = m.groupValues[2]
                m.groupValues[3].takeIf { it.isNotBlank() }?.let { notes.add(0, it) }
                s = m.groupValues[1].trim()
            }
            val comma = s.indexOf(", ")
            val (author, work) = if (comma > 0) s.substring(0, comma).trim() to s.substring(comma + 2).trim()
            else null to s.ifBlank { null }
            return Attribution(author, work, year, notes.joinToString(" · ").ifBlank { null }, url)
        }
    }
}
