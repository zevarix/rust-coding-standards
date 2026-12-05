<?php
declare(strict_types=1);

// SPDX-FileCopyrightText: 2026 Peder Klockmann (Zevarix)
// SPDX-License-Identifier: MIT OR Apache-2.0

/**
 * Use the most specific matching media range before comparing quality scores.
 * Both available representations use charset=utf-8.
 */
function preference(string $accept, string $type): array
{
    $ranks = ['*/*' => 0, 'text/*' => 2, $type => 4];
    $bestRank = -1;
    $bestQuality = 0.0;

    foreach (explode(',', strtolower($accept)) as $range) {
        $parts = array_map('trim', explode(';', $range));
        $media = array_shift($parts);
        if (!isset($ranks[$media])) {
            continue;
        }

        $rank = $ranks[$media];
        $quality = 1.0;
        foreach ($parts as $parameter) {
            if ($parameter === '') {
                continue;
            }
            [$name, $value] = array_pad(array_map('trim', explode('=', $parameter, 2)), 2, '');
            if ($name === 'q') {
                $quality = preg_match('/^(?:0(?:\.\d{0,3})?|1(?:\.0{0,3})?)$/D', $value)
                    ? (float) $value : 0.0;
            } elseif ($name === 'charset' && trim($value, '"') === 'utf-8') {
                $rank = $ranks[$media] + 1;
            } else {
                // This range requests a representation with a parameter we do not offer.
                continue 2;
            }
        }
        if ($rank > $bestRank || ($rank === $bestRank && $quality > $bestQuality)) {
            $bestRank = $rank;
            $bestQuality = $quality;
        }
    }

    return [$bestQuality, $bestRank];
}

header('Vary: Accept', false);
header('Cache-Control: no-store');
header('Link: </llms.txt>; rel="describedby", </index.md>; rel="alternate"; type="text/markdown"');

$method = $_SERVER['REQUEST_METHOD'];
if ($method !== 'GET' && $method !== 'HEAD') {
    header('Allow: GET, HEAD');
    http_response_code(405);
    exit;
}

$accept = trim($_SERVER['HTTP_ACCEPT'] ?? '');
$html = preference($accept === '' ? '*/*' : $accept, 'text/html');
$markdown = preference($accept === '' ? '*/*' : $accept, 'text/markdown');

if ($html[0] === 0.0 && $markdown[0] === 0.0) {
    http_response_code(406);
    exit;
}

$useMarkdown = $markdown[0] > $html[0] ||
    ($markdown[0] === $html[0] && $markdown[1] > $html[1]);
$filename = $useMarkdown ? 'index.md' : 'index.html';
$mediaType = $useMarkdown ? 'text/markdown' : 'text/html';

header("Content-Type: $mediaType; charset=utf-8");
if ($method === 'GET') {
    readfile(__DIR__ . '/' . $filename);
}
