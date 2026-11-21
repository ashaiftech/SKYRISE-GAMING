let balance = 1000;
let multiplier = 1;
let bet = 0;
let crashPoint = 0;
let gameInterval = null;
let playing = false;
let rewardCollected = false;

const balanceDisplay = document.getElementById("balance");
const multiplierDisplay = document.getElementById("multiplier");
const gameStatus = document.getElementById("gameStatus");
const gameMessage = document.getElementById("gameMessage");
const rocket = document.getElementById("rocket");
const startButton = document.getElementById("startGame");
const cashButton = document.getElementById("cashOut");

function updateBalance() {
    balanceDisplay.textContent = balance;
}

function goToGame() {
    document.getElementById("crashGame").scrollIntoView({
        behavior: "smooth"
    });
}

function startGame() {
    if (playing) return;

    bet = Number(document.getElementById("betAmount").value);

    if (!Number.isFinite(bet) || bet < 10) {
        gameMessage.textContent = "Minimum bet is 10 virtual coins.";
        return;
    }

    if (bet > balance) {
        gameMessage.textContent = "Not enough virtual coins!";
        return;
    }

    balance -= bet;
    updateBalance();

    multiplier = 1;
    crashPoint = 1.2 + Math.random() * 5;

    playing = true;

    multiplierDisplay.textContent = "1.00x";
    gameStatus.textContent = "Rocket is flying!";
    gameMessage.textContent = "Good luck!";
    rocket.textContent = "🚀";

    startButton.disabled = true;
    cashButton.disabled = false;

    gameInterval = setInterval(() => {
        multiplier += 0.05;

        multiplierDisplay.textContent =
            multiplier.toFixed(2) + "x";

        rocket.style.transform =
            "translateY(-" + Math.min(multiplier * 8, 120) + "px)";

        if (multiplier >= crashPoint) {
            crash();
        }

    }, 150);
}

function crash() {
    clearInterval(gameInterval);
    playing = false;

    gameStatus.textContent = "CRASHED!";
    rocket.textContent = "💥";

    gameMessage.textContent =
        "Rocket crashed at " + multiplier.toFixed(2) + "x.";

    startButton.disabled = false;
    cashButton.disabled = true;
}

function cashOut() {
    if (!playing) return;

    clearInterval(gameInterval);
    playing = false;

    const winnings = Math.floor(bet * multiplier);

    balance += winnings;
    updateBalance();

    gameStatus.textContent = "SUCCESSFUL CASH OUT!";
    rocket.textContent = "🏆";

    gameMessage.textContent =
        "You collected " + winnings +
        " virtual coins at " + multiplier.toFixed(2) + "x!";

    startButton.disabled = false;
    cashButton.disabled = true;
}

function restartGame() {
    clearInterval(gameInterval);
    playing = false;

    multiplier = 1;

    multiplierDisplay.textContent = "1.00x";
    gameStatus.textContent = "Ready to fly?";
    rocket.textContent = "🚀";

    gameMessage.textContent = "Game ready!";

    startButton.disabled = false;
    cashButton.disabled = true;
}

function collectReward() {
    if (rewardCollected) {
        alert("You have already collected today's demo reward!");
        return;
    }

    balance += 100;
    rewardCollected = true;

    updateBalance();

    alert("100 virtual coins added!");
}

function showLeaderboard() {
    alert("Leaderboard demo. Multiplayer rankings are not available yet.");
}

updateBalance();