<#
    덱의 한 장에 든 도형을 묶음 안까지 펴 위에서 아래 · 왼쪽에서 오른쪽 차례로 세운다 — 읽은 글의 차례, 장 안 표의 번호, 발표자 노트의 자리가 여기서 정해져 읽을 때와 고칠 때 같은 표를 가리킨다. 읽는 쪽과 입히는 쪽이 함께 빌릴 수 있게 홀로 선다 — 제
    값을 머리에 든다. 파워포인트 읽기(read-ppt.ps1)와 입히는 손의 파워포인트 바탕(putback-ppt.ps1)이 싣는다. 함수와 값만 든다 — 실어도 아무것도 안 돈다. 앞에 실릴 조각: office-values.ps1.
#>

# 묶음 안 묶음을 어디까지 펴나 — 그 아래는 도형 하나로 센다
$PPT_GROUP_DEPTH_MAX = 20  # 묶음 안의 묶음을 몇 겹까지 펴나(그 아래는 도형 하나로 센다)
# 노트 쪽 본문 자리의 꼴(ppPlaceholderBody)
$PPT_NOTES_BODY = 2

function Get-PptLeafShapes {
    <# 도형 모음을 묶음(msoGroup 6 · 묶음이 든 개체 틀 14) 안까지 편 낱 도형의 열 — 안 펴면 묶음 안 글과 그림이 빠진다. 깊이 상한을
       넘는 묶음은 도형 하나로 센다. 빌린 규격 — sejuone-cloud/pgpt-one-click-connect `office-com-read/scripts/read-office.ps1` 의
       `Write-PPTShape`(2ef0ddb3f65c). 손으로 따라간다 #>
    param($Shapes, [int]$Depth = 0)
    foreach ($shape in $Shapes) {
        $isGroup = $false
        try {
            $isGroup = ($shape.Type -eq $MSO_GROUP)
            if (-not $isGroup -and $shape.Type -eq $MSO_PLACEHOLDER) { $isGroup = ([int]$shape.PlaceholderFormat.ContainedType -eq $MSO_GROUP) }
        } catch { }
        if ($isGroup -and $Depth -lt $PPT_GROUP_DEPTH_MAX) {
            $items = $null
            try { $items = $shape.GroupItems } catch { }
            if ($items) { Get-PptLeafShapes -Shapes $items -Depth ($Depth + 1); continue }
        }
        $shape
    }
}

function Get-PptSeatedShapes {
    <# 장의 낱 도형(묶음 안까지)을 위 → 아래 · 왼 → 오른 · 같은 자리면 만든 차례로 세운다 — 묶음 안 도형도 장의 자리를 주므로 편 뒤 한
       번에 세운다. 조회(덱). 내는 것: [pscustomobject]@{ Shape; Top; Left; Z } 들 #>
    param($Slide)
    $z = 0
    $seated = foreach ($leaf in (Get-PptLeafShapes -Shapes $Slide.Shapes)) {
        $z++
        $top = 0.0; $left = 0.0
        try { $top = [double]$leaf.Top; $left = [double]$leaf.Left } catch { }
        [pscustomobject]@{ Shape = $leaf; Top = $top; Left = $left; Z = $z }
    }
    return @($seated | Sort-Object Top, Left, Z)
}

function Get-ShapeFlag($Shape, [string]$Name) {
    <# 도형의 Has* 속성 하나(HasTable · HasChart · HasSmartArt) — 못 물으면(그 앱 판에 없는 속성 · 던짐) 0. 셈 #>
    try { return [int]$Shape.$Name } catch { return 0 }
}

function Get-PptSlideTables {
    <# 장 안의 표를 자리 차례(Get-PptSeatedShapes)로 세운 열 — 1 부터 센 차례가 읽기가 찍는 그 장의 표 번호이고, 입히는 손이 받는 table
       번호다. 조회(덱). 내는 것: Get-PptSeatedShapes 의 [pscustomobject]@{ Shape; Top; Left; Z } 가운데 표인 것들 #>
    param($Slide)
    return @(Get-PptSeatedShapes $Slide | Where-Object { (Get-ShapeFlag $_.Shape 'HasTable') -eq $MSO_TRUE })
}

function Get-PptNotesBody {
    <# 장의 발표자 노트 본문 자리(노트 쪽의 본문 자리표시자) — 노트 쪽이나 본문 자리가 없으면 $null. 노트 쪽을 못 물으면 던진다(부르는
       쪽이 못 본 자리로 센다). 조회(덱) #>
    param($Slide)
    if (-not $Slide.HasNotesPage) { return $null }
    foreach ($ph in $Slide.NotesPage.Shapes.Placeholders) {
        if ([int]$ph.PlaceholderFormat.Type -eq $PPT_NOTES_BODY) { return $ph }
    }
    return $null
}
