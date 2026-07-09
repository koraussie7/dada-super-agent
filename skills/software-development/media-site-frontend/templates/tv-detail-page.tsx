import Image from 'next/image'
import Link from 'next/link'
import type { Metadata } from 'next'
import { tmdbPoster, tmdbBackdrop } from '@/lib/tmdb'
import { Star, Clock } from 'lucide-react'

const TMDB_KEY = process.env.NEXT_PUBLIC_TMDB_KEY || process.env.TMDB_KEY || ''

async function getShow(id: string) {
  try {
    const res = await fetch(
      `https://api.themoviedb.org/3/tv/${id}?api_key=${TMDB_KEY}&language=en-US&append_to_response=credits,videos,recommendations`,
      { next: { revalidate: 3600 } }
    )
    if (!res.ok) return null
    return res.json()
  } catch { return null }
}

// ⚠️ Next.js 15.2+ requires params to be a Promise — must await!
interface Props {
  params: Promise<{ id: string }>
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { id } = await params
  const show = await getShow(id)
  if (!show) return { title: 'TV show not found' }
  return {
    title: `${show.name} — Watch Online`,
    description: show.overview?.slice(0, 160),
    openGraph: {
      title: show.name,
      description: show.overview?.slice(0, 160),
      images: show.backdrop_path
        ? `https://image.tmdb.org/t/p/w780${show.backdrop_path}`
        : undefined,
    },
  }
}

export default async function TVDetailPage({ params }: Props) {
  const { id } = await params
  const show = await getShow(id)
  if (!show) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-[#05070a]">
        <div className="text-center">
          <h1 className="text-4xl font-bold text-white/20 mb-4">404</h1>
          <p className="text-white/40 mb-6">TV show not found</p>
          <Link href="/" className="text-white/60 hover:text-white transition-colors underline">Back to Home</Link>
        </div>
      </div>
    )
  }

  const backdrop = tmdbBackdrop(show.backdrop_path, 'original')
  const poster = tmdbPoster(show.poster_path, 'w500')
  const rating = (show.vote_average || 0).toFixed(1)
  const year = (show.first_air_date || '').slice(0, 4)

  return (
    <div className="min-h-screen bg-[#05070a]">
      {/* Backdrop */}
      <div className="relative h-[50vh] md:h-[60vh] overflow-hidden">
        <Image src={backdrop} alt="" fill className="object-cover" priority />
        <div className="absolute inset-0 bg-gradient-to-t from-[#05070a] via-[#05070a]/60 to-transparent" />
        <div className="absolute inset-0 vignette-overlay" />
      </div>

      {/* Content */}
      <div className="layout-container -mt-40 relative z-10 pb-16">
        <div className="flex flex-col md:flex-row gap-8">
          {/* Poster — proxied via tmdbPoster() at source level */}
          <div className="w-48 md:w-64 flex-shrink-0 mx-auto md:mx-0">
            <div className="aspect-[2/3] rounded-[10px] overflow-hidden bg-[rgb(11,15,20)] shadow-2xl">
              <Image src={poster} alt={show.name} width={500} height={750} className="object-cover w-full h-full" priority />
            </div>
          </div>

          {/* Info */}
          <div className="flex-1 pt-4">
            <h1 className="text-3xl md:text-4xl font-black text-white tracking-[-0.03em] mb-3">{show.name}</h1>

            <div className="flex flex-wrap items-center gap-3 mb-4 text-sm">
              <span className="flex items-center gap-1.5 text-yellow-400 font-medium">
                <Star className="w-4 h-4 fill-yellow-400" /> {rating}
              </span>
              {year && <><span className="w-1 h-1 rounded-full bg-white/20" /><span className="text-white/60">{year}</span></>}
              {show.number_of_seasons && <><span className="w-1 h-1 rounded-full bg-white/20" /><span className="text-white/60">{show.number_of_seasons} Seasons</span></>}
            </div>

            {show.genres?.length > 0 && (
              <div className="flex flex-wrap gap-2 mb-4">
                {show.genres.map((g: any) => (
                  <span key={g.id} className="text-xs px-3 py-1 rounded-full bg-white/10 text-white/70">{g.name}</span>
                ))}
              </div>
            )}

            {show.tagline && <p className="text-sm italic text-white/40 mb-4">&ldquo;{show.tagline}&rdquo;</p>}

            <p className="text-sm text-white/60 leading-relaxed max-w-2xl mb-6">{show.overview}</p>

            {/* Cast */}
            {show.credits?.cast?.length > 0 && (
              <div className="mb-6">
                <h3 className="text-sm font-semibold text-white/80 mb-3">Cast</h3>
                <div className="flex gap-4 overflow-x-auto pb-2">
                  {show.credits.cast.slice(0, 8).map((person: any) => (
                    <div key={person.id} className="flex-shrink-0 text-center w-20">
                      <div className="w-16 h-16 mx-auto rounded-full overflow-hidden bg-[rgb(11,15,20)] mb-1">
                        <Image
                          src={person.profile_path ? `https://image.tmdb.org/t/p/w185${person.profile_path}` : '/placeholder.png'}
                          alt={person.name} width={64} height={64} className="object-cover w-full h-full"
                        />
                      </div>
                      <p className="text-[0.6rem] text-white/60 truncate">{person.name}</p>
                      <p className="text-[0.5rem] text-white/30 truncate">{person.character}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Seasons (TV-specific) */}
            {show.seasons?.filter((s: any) => s.season_number > 0)?.length > 0 && (
              <div className="mb-6">
                <h3 className="text-sm font-semibold text-white/80 mb-3">Seasons</h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
                  {show.seasons.filter((s: any) => s.season_number > 0).slice(0, 8).map((season: any) => {
                    const seasonPoster = season.poster_path
                      ? `https://wsrv.nl/?url=${encodeURIComponent(`https://image.tmdb.org/t/p/w342${season.poster_path}`)}&output=webp&q=50&n=-1`
                      : '/placeholder.png'
                    return (
                      <div key={season.id} className="bg-[rgb(11,15,20)] rounded-lg p-2">
                        <div className="aspect-[2/3] rounded-md overflow-hidden bg-[rgb(15,20,25)] mb-2">
                          <Image src={seasonPoster} alt={season.name} width={200} height={300} className="object-cover w-full h-full" />
                        </div>
                        <p className="text-xs text-white/70 truncate">{season.name}</p>
                        <p className="text-[0.6rem] text-white/30">{season.episode_count} episodes</p>
                      </div>
                    )
                  })}
                </div>
              </div>
            )}

            {/* Recommendations */}
            {show.recommendations?.results?.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-white/80 mb-3">Recommended</h3>
                <div className="flex gap-4 overflow-x-auto pb-4">
                  {show.recommendations.results.slice(0, 10).map((rec: any) => {
                    const recPoster = rec.poster_path
                      ? `https://wsrv.nl/?url=${encodeURIComponent(`https://image.tmdb.org/t/p/w342${rec.poster_path}`)}&output=webp&q=50&n=-1`
                      : '/placeholder.png'
                    return (
                      <Link key={rec.id} href={`/tv/${rec.id}`} className="flex-shrink-0 w-28">
                        <div className="aspect-[2/3] rounded-[10px] overflow-hidden bg-[rgb(11,15,20)] mb-1">
                          <Image src={recPoster} alt={rec.name || ''} width={200} height={300} className="object-cover w-full h-full" />
                        </div>
                        <p className="text-[0.6rem] text-white/60 truncate">{rec.name}</p>
                      </Link>
                    )
                  })}
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
